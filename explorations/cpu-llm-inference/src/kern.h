// Kernels: 4-bit weight format "P4", its AMX matrix multiply, float helpers, thread team.
//
// P4 format. A matrix is N outputs x K inputs, cut into panels of 32 outputs. A panel is a sequence of steps,
// one per 64 inputs, each 17 cache lines (1088 bytes for 2048 weights = 4.25 bits per weight):
//     64 bytes   signed scale bytes b[output][2]      (one per block of 32 inputs)
//   1024 bytes   codes q + 8 in [0, 15], one nibble each: byte i of line n / 2 holds input i of outputs n (low) and n + 1 (high)
// A weight is  w = rs[n] * round(q * b / 8),  rs = one float per output. So the per-block scales of Q4_0 are folded
// into 8-bit integers by a table lookup while unpacking, and one int32 accumulator runs over the whole row. The unpacking
// cost does not depend on how many tokens are multiplied, which is what makes verifying many drafted tokens cheap.
//
// N4 format, for models whose weights were not trained for Q4_0's blocks (Qwen3). One scale per output and SEG steps (512 inputs). A segment is
//     128 bytes  float scale[output]
//   SEG x 1024 bytes  codes q + 8, two per byte as above: byte i of line n / 2 holds input i of outputs n (low) and n + 1 (high)
// The tile unit multiplies the packed bytes as they are, S = L + 16 H, and the masked ones, L. Then H = (S - L) / 16, exactly, in integers.
// One AND per 128 weights is all the unpacking there is; the 8 is taken out with the sum of the activations.
//
// Activations are stored token-interleaved: float x[token / 16][feature][token % 16], so every vector holds 16 tokens.
#pragma once
#include <immintrin.h>
#include <pthread.h>
#include <sched.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <functional>
#include <thread>
#include <vector>
#include "arch.h"
#include "gguf.h"
using f16 = _Float16;

constexpr int MR = 32;               // most token rows per forward pass
constexpr int PN = 32;               // outputs per panel
constexpr int STEP = 1088;           // bytes per 64-input step of a panel
constexpr int XS = MR * 64;          // bytes per 64-input step of a quantized activation block
#ifndef SEG
#define SEG 8                        // steps (of 64 inputs) that share one activation scale per token
#endif
constexpr int SEGMAX = 10240 / 64 / SEG + 1;
constexpr int N4SEG = SEG * 1024 + 128;  // bytes per segment of an N4 panel

template <class T> T* huge(size_t n) {  // zeroed, 2 MB aligned, transparent huge pages
    size_t bytes = (n * sizeof(T) + (4 << 20)) & ~(size_t)((2 << 20) - 1);
    char* b = (char*)mmap(nullptr, bytes + (2 << 20), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (b == MAP_FAILED) die("out of memory");
    b = (char*)(((uintptr_t)b + (2 << 20) - 1) & ~(uintptr_t)((2 << 20) - 1));
    madvise(b, bytes, MADV_HUGEPAGE); return (T*)b;
}

// ------------------------------------------------------------------------------------------------ profiling (make PROFILE=1)
#ifdef PROFILE
constexpr const char* KIND[] = {"other", "multiply", "wait", "attend", "quantize", "combine", "residual", "gate", "store", "heads", "kv"}; constexpr int KINDS = 11;
struct alignas(64) Prof { uint64_t t[KINDS]; }; inline Prof PROF[64]; inline thread_local int prof_tid = 0, prof_kind = 0; inline thread_local uint64_t prof_mark = 0;
struct Span { int was; static void turn(int k) { const uint64_t n = __rdtsc(); PROF[prof_tid].t[prof_kind] += n - prof_mark; prof_mark = n; prof_kind = k; }  // exclusive: time inside an inner span is not counted for the outer one
    explicit Span(int k) : was(prof_kind) { turn(k); } ~Span() { turn(was); } };
#define SPAN(k) Span span_##k(k)
#else
#define SPAN(k)
#endif
// ------------------------------------------------------------------------------------------------ threads
// A fixed team. run(f) executes f(tid) on every thread; inside, bar() is a barrier and loop() a dynamic loop.
// Dynamic scheduling matters here: neighbours' load makes one vCPU 2-3x slower than another at times.
struct Team {
    int T; std::function<void(int)> job; std::vector<std::thread> th;
    alignas(64) std::atomic<int> cnt{0}; alignas(64) std::atomic<int> ep{0}; struct alignas(64) Ctr { std::atomic<uint64_t> v{0}; }; Ctr next[64];  // items taken from the front (high half) and from the back (low half)
    alignas(64) std::atomic<int> jobs{0}; alignas(64) std::atomic<int> done{0}; std::atomic<bool> quit{false};
    // The CPUs this process may use (all, or those given by taskset or numactl), read before the first thread is pinned. Thread i gets the i-th.
    static const cpu_set_t& allowed() { static const cpu_set_t s = [] { cpu_set_t a; if (sched_getaffinity(0, sizeof a, &a)) die("cannot read the allowed CPUs"); return a; }(); return s; }
    static void pin(int i) {
        cpu_set_t s; CPU_ZERO(&s); i %= CPU_COUNT(&allowed()); for (int c = 0; c < CPU_SETSIZE; c++) if (CPU_ISSET(c, &allowed()) && !i--) CPU_SET(c, &s);
        if (pthread_setaffinity_np(pthread_self(), sizeof s, &s)) die("cannot pin a thread");
    }
    explicit Team(int T) : T(T) {
        if (syscall(SYS_arch_prctl, 0x1023, 18)) die("the kernel refused AMX");
        if (T < 1 || T > 64) die("1 to 64 threads");  // several arrays have 64 places
        pin(0);
        for (int i = 1; i < T; i++) th.emplace_back([this, i] {
            pin(i); int seen = 0;
#ifdef PROFILE
            prof_tid = i;
#endif
            for (;;) {
                int spins = 0; while (jobs.load(std::memory_order_acquire) == seen) { _mm_pause(); if (++spins > 20000) jobs.wait(seen); }
                seen++; if (quit) return; job(i); done.fetch_add(1, std::memory_order_release);
            }
        });
    }
    ~Team() { quit = true; jobs.fetch_add(1); jobs.notify_all(); for (auto& t : th) t.join(); }
    void run(std::function<void(int)> f) {
        job = std::move(f); done = 0; jobs.fetch_add(1, std::memory_order_release); jobs.notify_all();
        job(0); while (done.load(std::memory_order_acquire) != T - 1) _mm_pause();
    }
    void bar() {
        SPAN(2);
        int e = ep.load(std::memory_order_relaxed);
        if (cnt.fetch_add(1, std::memory_order_acq_rel) + 1 == T) { cnt.store(0, std::memory_order_relaxed); for (int i = 0; i < T; i++) next[i].v.store(0, std::memory_order_relaxed); ep.store(e + 1, std::memory_order_release); }
        else while (ep.load(std::memory_order_acquire) == e) _mm_pause();
    }
    static int first(int n, int t, int T) { return (int)((long)n * t / T); }
    // f(i, following i) for i in [0, n). Each thread owns a contiguous range and works from its front; when done it steals
    // from the back of the others' (the front may already be in their caches). Items are claimed one ahead, so that f can
    // prefetch the start of its next one. The caller must pass a barrier afterwards.
    template <class F> void loop(int tid, int n, F f) {
        int o = 0;
        auto claim = [&]() -> int { for (; o < T; o++) { const int v = (tid + o) % T, lo = first(n, v, T), c = first(n, v + 1, T) - lo; auto left = [&](uint64_t x) { return (long)(x >> 32) + (long)(uint32_t)x < c; };
                if (!left(next[v].v.load(std::memory_order_relaxed))) continue;
                const uint64_t x = next[v].v.fetch_add(o ? 1 : 1ull << 32, std::memory_order_relaxed); if (left(x)) return o ? lo + c - 1 - (int)(uint32_t)x : lo + (int)(x >> 32); } return -1; };
        for (int i = claim(), j; i >= 0; i = j) { j = claim(); f(i, j >= 0 ? j : i); }
    }
    template <class F> void dyn(int tid, int n, F f) { loop(tid, n, f); bar(); }
};

// ------------------------------------------------------------------------------------------------ P4 matrices
struct Mat {
    int N = 0, K = 0;                  // N is padded to a multiple of 32
    uint8_t* w = nullptr; float* rs = nullptr;
    bool n4 = false;                   // N4: scales are inside the panels, rs is all ones
    size_t panel_bytes() const { return n4 ? (size_t)K / 64 / SEG * N4SEG : (size_t)K / 64 * STEP; }
    const uint8_t* panel(int p) const { return w + p * panel_bytes(); }
    int panels() const { return N / PN; }
};

// Source of one output row: K/32 block scales d and K codes q in [-8, 7] (value = d * q, d may be negative).
struct Q4Row { std::vector<float> d; std::vector<int8_t> q; };

inline void q4_from_gguf(const GTensor& t, int64_t r, Q4Row& o) {
    const int64_t K = t.ne[0]; o.d.resize(K / 32); o.q.resize(K);
    if (t.type != G_Q4_0) die(t.name + " is not Q4_0");
    const uint8_t* p = t.row(r);
    for (int b = 0; b < K / 32; b++, p += 18) {
        f16 d; memcpy(&d, p, 2); o.d[b] = d;
        for (int j = 0; j < 16; j++) o.q[b * 32 + j] = (p[2 + j] & 15) - 8, o.q[b * 32 + 16 + j] = (p[2 + j] >> 4) - 8;
    }
}
inline void q4_from_f32(const float* x, int K, Q4Row& o) {  // Q4_0's rule: scale = (signed extreme) / -8
    o.d.resize(K / 32); o.q.resize(K);
    for (int b = 0; b < K / 32; b++) {
        float m = 0; for (int j = 0; j < 32; j++) if (fabsf(x[b * 32 + j]) > fabsf(m)) m = x[b * 32 + j];
        float d = m / -8, id = d ? 1 / d : 0; o.d[b] = d;
        for (int j = 0; j < 32; j++) o.q[b * 32 + j] = (int8_t)std::clamp((int)lrintf(x[b * 32 + j] * id), -8, 7);
    }
}

// row(n, out) fills output n, or returns false for a padding row.
inline Mat pack(int N, int K, const std::function<bool(int, Q4Row&)>& row) {
    Mat m; m.N = (N + PN - 1) / PN * PN; m.K = K; if (K % 64) die("K must be a multiple of 64");
    m.w = huge<uint8_t>(m.panels() * m.panel_bytes()); m.rs = huge<float>(m.N);
    std::atomic<int> nx{0}; std::vector<std::thread> th;
    for (int t = 0; t < 4; t++) th.emplace_back([&, t] {
        Team::pin(t); Q4Row r;  // otherwise all four inherit the CPU of the thread that starts them
        for (int p; (p = nx++) < m.panels();) for (int n = 0; n < PN; n++) {
            uint8_t* w = m.w + p * m.panel_bytes();
            if (p * PN + n >= N || !row(p * PN + n, r)) { m.rs[p * PN + n] = 0; continue; }
            float dm = 0; for (int b = 0; b < K / 32; b++) dm = std::max(dm, fabsf(r.d[b]));
            m.rs[p * PN + n] = dm * 8 / 127;
            for (int b = 0; b < K / 32; b++) {
                uint8_t* s = w + b / 2 * STEP; s[2 * n + b % 2] = dm ? (uint8_t)(int8_t)lrintf(r.d[b] / dm * 127) : 0;
                for (int i = 0; i < 32; i++) s[64 + n / 2 * 64 + b % 2 * 32 + i] |= (uint8_t)(r.q[b * 32 + i] + 8) << (4 * (n % 2));
            }
        }
    });
    for (auto& x : th) x.join();
    return m;
}

// LUT[scale][code] = round((code - 8) * scale / 8): one table lookup turns a 4-bit code into a weight with its block scale applied
struct Lut { alignas(64) int8_t t[256][16]; Lut() { for (int b = 0; b < 256; b++) for (int q = 0; q < 16; q++) t[b][q] = (int8_t)lrintf((q - 8) * (int8_t)b / 8.f); } };
inline const Lut LUT;

// one step (64 inputs x 32 outputs) to two AMX tiles of int8, one row per output. Scale bytes are fetched 8 at a time:
// load ports are the scarcest resource of the whole kernel.
static inline __attribute__((always_inline)) void unpack_step(const uint8_t* w, int8_t* B) {
    const __m512i lo = _mm512_set1_epi8(15), hi = _mm512_set1_epi64(0x1020408000000000ll);  // hi: bit matrix of (x >> 4) & 15
    const char* L = (const char*)LUT.t;
    auto T = [L](size_t a, size_t b) { return _mm512_mask_broadcast_i32x4(_mm512_broadcast_i32x4(_mm_load_si128((const __m128i*)(L + a))), 0xFF00, _mm_load_si128((const __m128i*)(L + b))); };
#pragma GCC unroll 8
    for (int n = 0; n < 8; n++) {
        uint64_t s; memcpy(&s, w + 8 * n, 8); const __m512i y = _mm512_load_si512(w + 64 + 128 * n), z = _mm512_load_si512(w + 128 + 128 * n);
        _mm512_store_si512(B + 256 * n, _mm512_shuffle_epi8(T(s << 4 & 0xFF0, s >> 4 & 0xFF0), _mm512_and_si512(y, lo)));
        _mm512_store_si512(B + 256 * n + 64, _mm512_shuffle_epi8(T(s >> 12 & 0xFF0, s >> 20 & 0xFF0), _mm512_gf2p8affine_epi64_epi8(y, hi, 0)));
        _mm512_store_si512(B + 256 * n + 128, _mm512_shuffle_epi8(T(s >> 28 & 0xFF0, s >> 36 & 0xFF0), _mm512_and_si512(z, lo)));
        _mm512_store_si512(B + 256 * n + 192, _mm512_shuffle_epi8(T(s >> 44 & 0xFF0, s >> 52 & 0xFF0), _mm512_gf2p8affine_epi64_epi8(z, hi, 0)));
    }
}

struct alignas(64) TileCfg { uint8_t palette = 1, start = 0, rsv[14] = {}; uint16_t colsb[16] = {}; uint8_t rows[16] = {}; };
static thread_local int tile_m = -1;
inline void tiles_for(int M) {  // sums 0, 1 and activations 6: tokens 0..15; sums 2, 3 and activations 7: tokens 16..31; 4, 5: weights
    if (M == tile_m) return;
    const int c0 = 4 * std::min(M, 16), c1 = 4 * std::max(M - 16, 1); TileCfg c; for (int i = 0; i < 8; i++) c.rows[i] = 16;
    c.colsb[0] = c.colsb[1] = c.colsb[6] = c0; c.colsb[2] = c.colsb[3] = c.colsb[7] = c1; c.colsb[4] = c.colsb[5] = 64;
    _tile_loadconfig(&c); tile_m = M;
}

extern int PREFETCH, PREFETCH2;  // bytes ahead of the weight stream: to L1, and further ahead to L2 (0: off)
// Quantized activations of a pass: q[step][token / 16][16 groups of 4 inputs][token % 16][4 inputs]; value = q * s[segment][token].
// A scale of its own for every segment of SEG steps keeps an outlier from costing the whole token its precision.
struct Act { int8_t* q; __m512 s[SEGMAX][MR / 16]; __m512i* sum;  // sum[step][token / 16]: 8 x the sum of the step's 64 activations, for N4
    explicit Act(int Kmax) : q(huge<int8_t>((size_t)Kmax / 64 * XS)), sum(huge<__m512i>((size_t)Kmax / 64 * 2)) {} };

// Y[m / 16][n][m % 16] = sum_k W8[n][k] x[k][m] for one panel. following: this thread's next panel, for prefetching.
inline void gemm_panel(const uint8_t* w, int steps, const Act& a, int M, __m512* Y, const uint8_t* following) {
    SPAN(1); constexpr int AHEAD = 2;  // tiles are loaded this many steps after they are stored, once the stores have left the store buffer
    alignas(64) int8_t ring[4][2048]; alignas(64) int32_t C[2][4][256]; const size_t end = (size_t)steps * STEP; const int G = M > 16 ? 2 : 1;
    tiles_for(M); _tile_zero(0); _tile_zero(1); if (M > 16) { _tile_zero(2); _tile_zero(3); }
    for (int k = 0; k < steps + AHEAD; k++) {
        if (k < steps) {
            size_t at; const uint8_t* pf;
            if (PREFETCH) { at = (size_t)k * STEP + PREFETCH; pf = at < end ? w + at : following + (at - end); for (int l = 0; l < STEP; l += 64) _mm_prefetch(pf + l, _MM_HINT_T0); }
            if (PREFETCH2) { at = (size_t)k * STEP + PREFETCH2; pf = at < end ? w + at : following + (at - end); for (int l = 0; l < STEP; l += 64) _mm_prefetch(pf + l, _MM_HINT_T1); }
            unpack_step(w + (size_t)k * STEP, ring[k & 3]);
        }
        if (k < AHEAD) continue;
        const int j = k - AHEAD; const int8_t *B = ring[j & 3], *A = a.q + (size_t)j * XS;
        _tile_loadd(4, B, 64); _tile_loadd(5, B + 1024, 64);
        _tile_loadd(6, A, 64); _tile_dpbssd(0, 4, 6); _tile_dpbssd(1, 5, 6);
        if (M > 16) { _tile_loadd(7, A + 1024, 64); _tile_dpbssd(2, 4, 7); _tile_dpbssd(3, 5, 7); }
        if ((j + 1) % SEG && j + 1 < steps) continue;
        const int sg = j / SEG; int32_t(*c)[256] = C[sg & 1];
        _tile_stored(0, c[0], 64); _tile_stored(1, c[1], 64); _tile_zero(0); _tile_zero(1);
        if (M > 16) { _tile_stored(2, c[2], 64); _tile_stored(3, c[3], 64); _tile_zero(2); _tile_zero(3); }
        for (int z = std::max(sg - 1, 0); z < (j + 1 == steps ? sg + 1 : sg); z++) for (int g = 0; g < G; g++) {  // read back one segment late: a tile store does not forward to loads
            const __m512 s = a.s[z][g]; const int32_t* q = C[z & 1][2 * g]; __m512* y = Y + 32 * g;
            if (!z) for (int n = 0; n < 32; n++) y[n] = _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_load_si512(q + n * 16)), s);
            else for (int n = 0; n < 32; n++) y[n] = _mm512_fmadd_ps(_mm512_cvtepi32_ps(_mm512_load_si512(q + n * 16)), s, y[n]); }
    }
}

// The same for an N4 panel.
inline void gemm_panel_n4(const uint8_t* w, int steps, const Act& a, int M, __m512* Y, const uint8_t* following) {
    SPAN(1); constexpr int AHEAD = 2; const size_t end = (size_t)steps / SEG * N4SEG; const int G = M > 16 ? 2 : 1; const __m512i lo = _mm512_set1_epi8(15);
    alignas(64) uint8_t ring[4][1024]; alignas(64) int32_t C[2][4][256]; tiles_for(M); _tile_zero(0); _tile_zero(1); if (M > 16) { _tile_zero(2); _tile_zero(3); }
    auto at = [&](int k) { return (size_t)k * 1024 + (k / SEG + 1) * 128; };
    auto ahead = [&](size_t o) { return o < end ? w + o : following + (o - end); };
    auto finish = [&](int z) { const float* s = (const float*)(w + (size_t)z * N4SEG);
        for (int g = 0; g < G; g++) { __m512i off = _mm512_setzero_si512(); for (int k = z * SEG; k < (z + 1) * SEG; k++) off = _mm512_add_epi32(off, a.sum[k * 2 + g]);
            const int32_t *l = C[z & 1][2 * g], *b = l + 256; __m512* y = Y + 32 * g; const __m512 as = a.s[z][g];
#pragma GCC unroll 2
            for (int i = 0; i < 16; i++) { const __m512i L = _mm512_load_si512(l + 16 * i), U = _mm512_srai_epi32(_mm512_sub_epi32(_mm512_load_si512(b + 16 * i), L), 4);
                const __m512 u = _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_sub_epi32(L, off)), as), v = _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_sub_epi32(U, off)), as), su = _mm512_set1_ps(s[2 * i]), sv = _mm512_set1_ps(s[2 * i + 1]);
                if (z) y[2 * i] = _mm512_fmadd_ps(u, su, y[2 * i]), y[2 * i + 1] = _mm512_fmadd_ps(v, sv, y[2 * i + 1]); else y[2 * i] = _mm512_mul_ps(u, su), y[2 * i + 1] = _mm512_mul_ps(v, sv); } } };
    for (int k = 0; k < steps + AHEAD; k++) {
        if (k < steps) { const size_t o = at(k); if (PREFETCH) { const uint8_t* p = ahead(o + PREFETCH); for (int l = 0; l < 1024; l += 64) _mm_prefetch(p + l, _MM_HINT_T0); }
            if (PREFETCH2) { const uint8_t* p = ahead(o + PREFETCH2); for (int l = 0; l < 1024; l += 64) _mm_prefetch(p + l, _MM_HINT_T1); }
#pragma GCC unroll 16
            for (int i = 0; i < 16; i++) _mm512_store_si512(ring[k & 3] + 64 * i, _mm512_and_si512(_mm512_load_si512(w + o + 64 * i), lo)); }
        if (k < AHEAD) continue;
        const int j = k - AHEAD; const int8_t* A = a.q + (size_t)j * XS;
        _tile_loadd(4, w + at(j), 64); _tile_loadd(5, ring[j & 3], 64); _tile_loadd(6, A, 64); _tile_dpbusd(0, 5, 6); _tile_dpbusd(1, 4, 6);
        if (M > 16) { _tile_loadd(7, A + 1024, 64); _tile_dpbusd(2, 5, 7); _tile_dpbusd(3, 4, 7); }
        if ((j + 1) % SEG) continue;
        const int z = j / SEG; int32_t(*c)[256] = C[z & 1]; _tile_stored(0, c[0], 64); _tile_stored(1, c[1], 64); _tile_zero(0); _tile_zero(1);
        if (M > 16) { _tile_stored(2, c[2], 64); _tile_stored(3, c[3], 64); _tile_zero(2); _tile_zero(3); }
        if (z) finish(z - 1); if (j + 1 == steps) finish(z);  // one segment late, as above
    }
}
inline void gemm_panel(const Mat& m, int p, const Act& a, int M, __m512* Y, const uint8_t* following) { if (m.n4) gemm_panel_n4(m.panel(p), m.K / 64, a, M, Y, following); else gemm_panel(m.panel(p), m.K / 64, a, M, Y, following); }

inline float n4_from_f32(const float* x, uint8_t* q) {  // 512 inputs of one output: codes and the scale with the smallest squared error among several
    __m512 mx = _mm512_setzero_ps(), mn = mx; for (int i = 0; i < 512; i += 16) { const __m512 v = _mm512_loadu_ps(x + i); mx = _mm512_max_ps(mx, v); mn = _mm512_min_ps(mn, v); }
    const float hi = _mm512_reduce_max_ps(mx), lo = _mm512_reduce_min_ps(mn), top = hi > -lo ? hi : lo; float best = 1e30f, bd = 0; if (top == 0) { std::fill(q, q + 512, 8); return 0; }
    auto code = [&](int i, __m512 id) { return _mm512_max_ps(_mm512_min_ps(_mm512_roundscale_ps(_mm512_mul_ps(_mm512_loadu_ps(x + i), id), 0), _mm512_set1_ps(7)), _mm512_set1_ps(-8)); };
    for (int k = 0; k < 24; k++) { const __m512 id = _mm512_set1_ps(1 / (top / -8 * (0.4f + 0.027f * k))); __m512 xq = _mm512_setzero_ps(), qq = xq, e = xq;
        for (int i = 0; i < 512; i += 16) { const __m512 c = code(i, id); xq = _mm512_fmadd_ps(c, _mm512_loadu_ps(x + i), xq); qq = _mm512_fmadd_ps(c, c, qq); }
        const float o = _mm512_reduce_add_ps(xq) / _mm512_reduce_add_ps(qq); for (int i = 0; i < 512; i += 16) { const __m512 r = _mm512_fnmadd_ps(code(i, id), _mm512_set1_ps(o), _mm512_loadu_ps(x + i)); e = _mm512_fmadd_ps(r, r, e); }
        const float es = _mm512_reduce_add_ps(e); if (es < best) { best = es; bd = o; for (int i = 0; i < 512; i += 16) _mm_storeu_si128((__m128i*)(q + i), _mm512_cvtepi32_epi8(_mm512_add_epi32(_mm512_cvtps_epi32(code(i, id)), _mm512_set1_epi32(8)))); } }
    return bd;
}
// An N4 matrix from codes [N][K] (0 .. 15, meaning code - 8) and scales [N][K / 512]. row(n) returns false for a padding row.
inline Mat pack_n4(int N, int K, const std::function<bool(int, uint8_t*, float*)>& row) {
    Mat m; m.n4 = true; m.N = (N + PN - 1) / PN * PN; m.K = K; if (K % (64 * SEG)) die("N4: the number of inputs must be a multiple of 512");
    m.w = huge<uint8_t>(m.panels() * m.panel_bytes()); m.rs = huge<float>(m.N); std::fill(m.rs, m.rs + m.N, 1.f);
    std::atomic<int> nx{0}; std::vector<std::thread> th;
    for (int t = 0; t < 4; t++) th.emplace_back([&, t] { Team::pin(t); std::vector<uint8_t> q(K); std::vector<float> s(K / 512);
        for (int p; (p = nx++) < m.panels();) for (int n = 0; n < PN; n++) { if (p * PN + n >= N || !row(p * PN + n, q.data(), s.data())) std::fill(q.begin(), q.end(), 8), std::fill(s.begin(), s.end(), 0.f);
            for (int z = 0; z < K / 512; z++) { uint8_t* w = m.w + p * m.panel_bytes() + (size_t)z * N4SEG; ((float*)w)[n] = s[z]; for (int i = 0; i < 512; i++) w[128 + i / 64 * 1024 + n / 2 * 64 + i % 64] |= q[z * 512 + i] << (4 * (n % 2)); } } });
    for (auto& x : th) x.join(); return m;
}

// ------------------------------------------------------------------------------------------------ float helpers
static inline __m512 exp512(__m512 x) {  // relative error below 2e-7 on the clamped range
    x = _mm512_max_ps(_mm512_min_ps(x, _mm512_set1_ps(88.f)), _mm512_set1_ps(-87.f));
    const __m512 n = _mm512_roundscale_ps(_mm512_mul_ps(x, _mm512_set1_ps(1.44269504f)), 0);
    const __m512 r = _mm512_fnmadd_ps(n, _mm512_set1_ps(1.42860677e-6f), _mm512_fnmadd_ps(n, _mm512_set1_ps(0.693145752f), x));
    __m512 p = _mm512_set1_ps(1.f / 720);
    for (float c : {1.f / 120, 1.f / 24, 1.f / 6, .5f, 1.f, 1.f}) p = _mm512_fmadd_ps(p, r, _mm512_set1_ps(c));
    return _mm512_scalef_ps(p, n);
}
static inline __m512 sigmoid512(__m512 x) { const __m512 o = _mm512_set1_ps(1); return _mm512_div_ps(o, _mm512_add_ps(o, exp512(_mm512_sub_ps(_mm512_setzero_ps(), x)))); }
static inline float sumsq(const float* x, int n) { __m512 s = _mm512_setzero_ps(), t = s; for (int i = 0; i < n; i += 32) { __m512 a = _mm512_loadu_ps(x + i), b = _mm512_loadu_ps(x + i + 16); s = _mm512_fmadd_ps(a, a, s); t = _mm512_fmadd_ps(b, b, t); } return _mm512_reduce_add_ps(_mm512_add_ps(s, t)); }
static inline float rms_inv(const float* x, int n, float eps) { return 1 / sqrtf(sumsq(x, n) / n + eps); }

static inline __m512i quad(__m512 a, __m512 b, __m512 c, __m512 d) {  // 4 inputs x 16 tokens to bytes [token][input]
    const __m512i m = _mm512_set1_epi32(255);
    const __m512i x = _mm512_or_si512(_mm512_and_si512(_mm512_cvtps_epi32(a), m), _mm512_slli_epi32(_mm512_and_si512(_mm512_cvtps_epi32(b), m), 8));
    const __m512i y = _mm512_or_si512(_mm512_and_si512(_mm512_cvtps_epi32(c), m), _mm512_slli_epi32(_mm512_cvtps_epi32(d), 8));
    return _mm512_or_si512(x, _mm512_slli_epi32(y, 16));
}
static inline void tr16(__m512* r) {  // in-place 16 x 16 transpose
    __m512 t[16];
    for (int i = 0; i < 16; i += 2) t[i] = _mm512_unpacklo_ps(r[i], r[i + 1]), t[i + 1] = _mm512_unpackhi_ps(r[i], r[i + 1]);
    for (int i = 0; i < 16; i += 4) for (int j = 0; j < 2; j++) { r[i + 2 * j] = _mm512_shuffle_ps(t[i + j], t[i + 2 + j], 0x44); r[i + 2 * j + 1] = _mm512_shuffle_ps(t[i + j], t[i + 2 + j], 0xEE); }
    for (int i = 0; i < 16; i += 8) for (int j = 0; j < 4; j++) { t[i + j] = _mm512_shuffle_f32x4(r[i + j], r[i + 4 + j], 0x88); t[i + 4 + j] = _mm512_shuffle_f32x4(r[i + j], r[i + 4 + j], 0xDD); }
    for (int j = 0; j < 8; j++) { r[j] = _mm512_shuffle_f32x4(t[j], t[8 + j], 0x88); r[8 + j] = _mm512_shuffle_f32x4(t[j], t[8 + j], 0xDD); }
}

// ------------------------------------------------------------------------------------------------ attention
// Everything here is multiplied by AMX in integers: keys, values and queries are int8 with one scale per token and head, attention
// weights are 16-bit, split in two bytes. Integer sums do not depend on the order of the slots, and a drafted token sits in another
// slot than it will after acceptance; so tree decoding equals plain decoding bit for bit.
struct KV {  // cache of one layer
    static constexpr int H = HKV, D = ::D; int cap = 0; int8_t *K = nullptr, *V = nullptr; float *sk = nullptr, *sv = nullptr;
    void init(int c) { cap = (c + 63) / 64 * 64; K = huge<int8_t>((size_t)H * cap * D); V = huge<int8_t>((size_t)H * cap * D); sk = huge<float>((size_t)H * cap); sv = huge<float>((size_t)H * cap); }
    int8_t* k(int h, int s) const { return K + ((size_t)h * cap + s / 16 * 16) * D + s % 16 * 4; }                  // + d / 4 * 64 + d % 4
    int8_t* v(int h, int s) const { return V + ((size_t)h * cap + s / 64 * 64) * D + s % 64 / 4 * 64 + s % 4; }     // + d / 16 * 1024 + d % 16 * 4
    static __m512 scale(const __m512* x) { __m512 m = _mm512_set1_ps(1e-20f); for (int d = 0; d < D; d++) m = _mm512_max_ps(m, _mm512_abs_ps(x[d])); return _mm512_mul_ps(m, _mm512_set1_ps(1.f / 127)); }
    // key and value (overwritten) of n <= 16 tokens for slots s ..; kx[d], vx[d]: dimension d of 16 tokens
    void put(int h, int s, int n, const __m512* kx, __m512* vx) {
        const __mmask16 all = (__mmask16)((1u << n) - 1); const __m512 one = _mm512_set1_ps(1), ks = scale(kx), vs = scale(vx), ik = _mm512_div_ps(one, ks), iv = _mm512_div_ps(one, vs);
        _mm512_mask_storeu_ps(sk + (size_t)h * cap + s, all, ks); _mm512_mask_storeu_ps(sv + (size_t)h * cap + s, all, vs);
        const int o = s % 16, a = std::min(n, 16 - o); int8_t* p = k(h, s);
        for (int i = 0; i < D / 4; i++, p += 64) { const __m512i q = quad(_mm512_mul_ps(kx[4 * i], ik), _mm512_mul_ps(kx[4 * i + 1], ik), _mm512_mul_ps(kx[4 * i + 2], ik), _mm512_mul_ps(kx[4 * i + 3], ik));
            _mm512_mask_storeu_epi32(p, (__mmask16)((1u << a) - 1), q); if (a < n) _mm512_mask_storeu_epi32(p - o * 4 + 16 * D, (__mmask16)((1u << (n - a)) - 1), _mm512_maskz_compress_epi32((__mmask16)(0xFFFFu << a), q)); }
        for (int g = 0; g < D / 16; g++) { __m512* x = vx + 16 * g; for (int j = 0; j < 16; j++) x[j] = _mm512_mul_ps(x[j], iv); tr16(x);
            for (int r = 0; r < n; r++) { const int b = (s + r) % 4; _mm512_mask_storeu_epi8(v(h, s + r) - b + g * 1024, 0x1111111111111111ull << b, _mm512_sll_epi32(_mm512_cvtps_epi32(x[r]), _mm_cvtsi32_si128(8 * b))); } }
    }
    void move(int h, int from, int to) {
        const int32_t* a = (const int32_t*)k(h, from); int32_t* b = (int32_t*)k(h, to); for (int i = 0; i < D / 4; i++) b[i * 16] = a[i * 16];
        const int8_t* c = v(h, from); int8_t* d = v(h, to); for (int g = 0; g < D / 16; g++) for (int j = 0; j < 16; j++) d[g * 1024 + j * 4] = c[g * 1024 + j * 4];
        sk[(size_t)h * cap + to] = sk[(size_t)h * cap + from]; sv[(size_t)h * cap + to] = sv[(size_t)h * cap + from];
    }
};
// R <= 32 queries of one kv head (q [32][128] with scales sq) over slots [lo, hi). mask(r, scores, s0, L) edits the scores of query r
// (scores[i] belongs to slot s0 + i). out[r] = sum of softmax(scores) * V.
template <class Mask> void attend(const KV& kv, int h, const int8_t* q, const float* sq, int R, int lo, int hi, Mask mask, float* const* out) {
    SPAN(3); constexpr int D = KV::D; const int s0 = lo / 64 * 64, L = (hi + 63) / 64 * 64 - s0, LF = L + 16, LB = L + 64; const bool two = R > 16;  // row strides off powers of two
    constexpr int MOST = 32768;  // the softmax sum below is scaled for at most this many slots
    static thread_local float* F = huge<float>((size_t)32 * (MOST + 16)); static thread_local uint8_t* P = huge<uint8_t>((size_t)64 * (MOST + 64)); if (L > MOST) die("attention: context too long");
    static thread_local std::vector<uint8_t> used; used.assign(L / 64 * 2, 0); tiles_for(32); const size_t at = (size_t)h * kv.cap + s0;
    for (int s = 0; s < L; s += 32) { const int8_t* K = kv.K + (at + s) * D; _tile_zero(0); _tile_zero(1); _tile_zero(2); _tile_zero(3);
        for (int j = 0; j < 2; j++) { _tile_loadd(6, K + j * 1024, 64); _tile_loadd(7, K + 16 * D + j * 1024, 64); _tile_loadd(4, q + j * 64, D); _tile_dpbssd(0, 4, 6); _tile_dpbssd(2, 4, 7);
            if (two) { _tile_loadd(5, q + 16 * D + j * 64, D); _tile_dpbssd(1, 5, 6); _tile_dpbssd(3, 5, 7); } }
        _tile_stored(0, F + s, LF * 4); _tile_stored(2, F + s + 16, LF * 4); if (two) { _tile_stored(1, F + 16 * LF + s, LF * 4); _tile_stored(3, F + 16 * LF + s + 16, LF * 4); } }
    float unit[32]; const float *sk = kv.sk + at, *sv = kv.sv + at; const __m512 fix = _mm512_set1_ps(0x1p19f);
    for (int r = 0; r < R; r++) { float* f = F + (size_t)r * LF; const __m512 u = _mm512_set1_ps(sq[r]);
        for (int i = 0; i < L; i += 16) _mm512_storeu_ps(f + i, _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_loadu_si512(f + i)), _mm512_mul_ps(_mm512_load_ps(sk + i), u)));
        mask(r, f, s0, L); __m512 m = _mm512_set1_ps(-INFINITY); for (int i = 0; i < L; i += 16) m = _mm512_max_ps(m, _mm512_loadu_ps(f + i));
        const __m512 mx = _mm512_set1_ps(_mm512_reduce_max_ps(m)), cut = _mm512_set1_ps(-16); __m512i z = _mm512_setzero_si512(); m = _mm512_setzero_ps();  // the sum of the weights is an integer too
        for (int i = 0; i < L; i += 16) { const __m512 x = _mm512_sub_ps(_mm512_loadu_ps(f + i), mx); const __mmask16 on = _mm512_cmp_ps_mask(x, cut, _CMP_GT_OQ); if (!on) { _mm512_storeu_ps(f + i, _mm512_setzero_ps()); continue; }
            const __m512 e = _mm512_maskz_mov_ps(on, exp512(x)), w = _mm512_mul_ps(e, _mm512_load_ps(sv + i)); z = _mm512_add_epi32(z, _mm512_cvtps_epi32(_mm512_mul_ps(e, fix))); m = _mm512_max_ps(m, w); _mm512_storeu_ps(f + i, w); }
        long zs = 0; alignas(64) int32_t zi[16]; _mm512_store_si512(zi, z); for (int x : zi) zs += x; const float wm = _mm512_reduce_max_ps(m); unit[r] = (float)(wm / 65535. / (zs * 0x1p-19));
        const __m512 to = _mm512_set1_ps(65535 / wm); const __m512i lb = _mm512_set1_epi32(255);
        for (int i = 0; i < L; i += 64) { __m512i a[4], o = _mm512_setzero_si512(); for (int j = 0; j < 4; j++) a[j] = _mm512_cvtps_epi32(_mm512_mul_ps(_mm512_loadu_ps(f + i + 16 * j), to)), o = _mm512_or_si512(o, a[j]);
            uint8_t *p0 = P + (size_t)r * LB + i, *p1 = p0 + (size_t)32 * LB; if (!_mm512_test_epi32_mask(o, o)) { _mm512_storeu_si512(p0, o); _mm512_storeu_si512(p1, o); continue; }
            used[i / 64] = 1; used[L / 64 + i / 64] |= _mm512_cmpgt_epi32_mask(o, lb) != 0;
            for (int j = 0; j < 4; j++) { _mm_storeu_si128((__m128i*)(p0 + 16 * j), _mm512_cvtepi32_epi8(a[j])); _mm_storeu_si128((__m128i*)(p1 + 16 * j), _mm512_cvtepi32_epi8(_mm512_srli_epi32(a[j], 8))); } } }
    alignas(64) int32_t O[2][32][D];
    for (int d = 0; d < D; d += 32) for (int b = 0; b < 2; b++) { const uint8_t *p = P + (size_t)b * 32 * LB, *on = &used[b * L / 64]; _tile_zero(0); _tile_zero(1); _tile_zero(2); _tile_zero(3);
        for (int s = 0; s < L; s += 64) if (on[s / 64]) { const int8_t* V = kv.V + (at + s) * D + d * 64; _tile_loadd(6, V, 64); _tile_loadd(7, V + 1024, 64); _tile_loadd(4, p + s, LB); _tile_dpbusd(0, 4, 6); _tile_dpbusd(2, 4, 7);
            if (two) { _tile_loadd(5, p + 16 * LB + s, LB); _tile_dpbusd(1, 5, 6); _tile_dpbusd(3, 5, 7); } }
        _tile_stored(0, O[b][0] + d, D * 4); _tile_stored(2, O[b][0] + d + 16, D * 4); if (two) { _tile_stored(1, O[b][16] + d, D * 4); _tile_stored(3, O[b][16] + d + 16, D * 4); } }
    for (int r = 0; r < R; r++) for (int d = 0; d < D; d += 16)
        _mm512_storeu_ps(out[r] + d, _mm512_mul_ps(_mm512_set1_ps(unit[r]), _mm512_fmadd_ps(_mm512_cvtepi32_ps(_mm512_load_si512(O[1][r] + d)), _mm512_set1_ps(256), _mm512_cvtepi32_ps(_mm512_load_si512(O[0][r] + d)))));
}
