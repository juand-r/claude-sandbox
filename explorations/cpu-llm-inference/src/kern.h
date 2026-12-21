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

template <class T> T* huge(size_t n) {  // zeroed, 2 MB aligned, transparent huge pages
    size_t bytes = (n * sizeof(T) + (4 << 20)) & ~(size_t)((2 << 20) - 1);
    char* b = (char*)mmap(nullptr, bytes + (2 << 20), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (b == MAP_FAILED) die("out of memory");
    b = (char*)(((uintptr_t)b + (2 << 20) - 1) & ~(uintptr_t)((2 << 20) - 1));
    madvise(b, bytes, MADV_HUGEPAGE); return (T*)b;
}

// ------------------------------------------------------------------------------------------------ profiling (make PROFILE=1)
#ifdef PROFILE
struct alignas(64) Prof { uint64_t t[4]; }; inline Prof PROF[64]; inline thread_local int prof_tid = 0;  // 0 multiply, 1 waiting, 2 attention
struct Span { int k; uint64_t a = __rdtsc(); explicit Span(int k) : k(k) {} ~Span() { PROF[prof_tid].t[k] += __rdtsc() - a; } };
#define SPAN(k) Span span_##k(k)
#else
#define SPAN(k)
#endif
// ------------------------------------------------------------------------------------------------ the weight feed
// Every thread knows the sequence of weights it is going to read: its own range of every matrix, in order of use, round and
// round. The feed is a cursor that runs ahead of the multiplications by up to LEAD bytes and prefetches into L2. It is
// advanced from everywhere (multiplies, norms, attention, waiting at barriers), so memory never idles while a core computes.
// The issue rate is paced by the clock: requests beyond what one core can pull from DRAM only reach L3, and delay everything else.
extern long LEAD; extern float FEED_RATE;  // bytes ahead; bytes per time stamp tick
struct Feed {
    static constexpr long NEAR = 4352;
    struct Region { const uint8_t* p; long bytes, start; }; std::vector<Region> reg; long total = 0; int r = 0; long off = 0, lead = 0; uint64_t last = 0;
    void add(const uint8_t* p, long bytes) { reg.push_back({p, bytes, total}); total += bytes; }
    void clear() { reg.clear(); total = off = lead = 0; r = 0; }
    void begin(int region) {  // the thread starts on its range of this matrix: how far ahead is the cursor?
        if (reg.empty()) return; lead = reg[r].start + off - reg[region].start; if (lead < 0) lead += total;
        if (lead > 2 * LEAD) r = region, off = 0, lead = 0;
    }
    void skip(long bytes) { lead += bytes; off += bytes; if (off >= reg[r].bytes) { off -= reg[r].bytes; if (++r == (int)reg.size()) r = 0; } }
    inline __attribute__((always_inline)) void used(long bytes) {  // the multiply consumed this much; never let the cursor fall behind what it needs next
        if (!total) return; lead -= bytes; if (lead < NEAR) skip(NEAR - lead);
    }
    inline __attribute__((always_inline)) void issue(int lines) {
        const uint8_t* q = reg[r].p + off; for (int i = 0; i < lines; i++) _mm_prefetch(q + i * 64, _MM_HINT_T1);
        const long n = std::min<long>(lines * 64, reg[r].bytes - off); lead += n; off += n; if (off == reg[r].bytes) { off = 0; if (++r == (int)reg.size()) r = 0; }
    }
    inline __attribute__((always_inline)) void go() {  // outside multiplies: gain distance, paced by the clock
        if (lead >= LEAD || !total) return;
        const uint64_t t = __rdtsc(); const int lines = std::min(32, (int)((float)(long)(t - last) * FEED_RATE * (1.f / 64))); if (lines < 4) return; last = t; issue(lines);
    }
    inline __attribute__((always_inline)) void hold() { if (total && LEAD) issue(17); }  // inside multiplies: keep the distance
};
inline thread_local Feed FEED;

// ------------------------------------------------------------------------------------------------ threads
// A fixed team. run(f) executes f(tid) on every thread; inside, bar() is a barrier and loop() a dynamic loop.
// Dynamic scheduling matters here: neighbours' load makes one vCPU 2-3x slower than another at times.
struct Team {
    int T; std::function<void(int)> job; std::vector<std::thread> th;
    alignas(64) std::atomic<int> cnt{0}; alignas(64) std::atomic<int> ep{0}; struct alignas(64) Ctr { std::atomic<uint64_t> v{0}; }; Ctr next[64];  // items taken from the front (high half) and from the back (low half)
    alignas(64) std::atomic<int> jobs{0}; alignas(64) std::atomic<int> done{0}; std::atomic<bool> quit{false};
    static void pin(int c) { cpu_set_t s; CPU_ZERO(&s); CPU_SET(c, &s); pthread_setaffinity_np(pthread_self(), sizeof s, &s); }
    explicit Team(int T) : T(T) {
        if (syscall(SYS_arch_prctl, 0x1023, 18)) die("the kernel refused AMX");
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
        SPAN(1);
        int e = ep.load(std::memory_order_relaxed);
        if (cnt.fetch_add(1, std::memory_order_acq_rel) + 1 == T) { cnt.store(0, std::memory_order_relaxed); for (int i = 0; i < T; i++) next[i].v.store(0, std::memory_order_relaxed); ep.store(e + 1, std::memory_order_release); }
        else while (ep.load(std::memory_order_acquire) == e) { FEED.go(); _mm_pause(); }
    }
    static int first(int n, int t, int T) { return (int)((long)n * t / T); }
    // f(i, following i, own) for i in [0, n). Each thread owns a contiguous range and works from its front; when done it steals
    // from the back of the others' (the front may already be in their caches). Items are claimed one ahead, so that f can
    // prefetch the start of its next one. The caller must pass a barrier afterwards.
    template <class F> void loop(int tid, int n, F f) {
        int o = 0; struct It { int i; bool own; };
        auto claim = [&]() -> It { for (; o < T; o++) { const int v = (tid + o) % T, lo = first(n, v, T), c = first(n, v + 1, T) - lo; auto left = [&](uint64_t x) { return (long)(x >> 32) + (long)(uint32_t)x < c; };
                if (!left(next[v].v.load(std::memory_order_relaxed))) continue;
                const uint64_t x = next[v].v.fetch_add(o ? 1 : 1ull << 32, std::memory_order_relaxed); if (left(x)) return {o ? lo + c - 1 - (int)(uint32_t)x : lo + (int)(x >> 32), !o}; } return {-1, false}; };
        for (It i = claim(), j; i.i >= 0; i = j) { j = claim(); f(i.i, j.i >= 0 ? j.i : i.i, i.own); }
    }
    template <class F> void dyn(int tid, int n, F f) { loop(tid, n, f); bar(); }
};

// ------------------------------------------------------------------------------------------------ P4 matrices
struct Mat {
    int N = 0, K = 0;                  // N is padded to a multiple of 32
    uint8_t* w = nullptr; float* rs = nullptr;
    int per = 1, region = -1;          // panels handled together as one work item; index in the feed
    size_t panel_bytes() const { return (size_t)K / 64 * STEP; }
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
    for (int t = 0; t < 4; t++) th.emplace_back([&] {
        Q4Row r;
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

// one step (64 inputs x 32 outputs) to two AMX tiles of int8, one row per output
static inline __attribute__((always_inline)) void unpack_step(const uint8_t* w, int8_t* B) {
    const __m512i lo = _mm512_set1_epi8(15), hi = _mm512_set1_epi64(0x1020408000000000ll);  // hi: bit matrix of (x >> 4) & 15
    auto T = [](unsigned a, unsigned b) { return _mm512_mask_broadcast_i32x4(_mm512_broadcast_i32x4(_mm_load_si128((const __m128i*)LUT.t[a])), 0xFF00, _mm_load_si128((const __m128i*)LUT.t[b])); };
#pragma GCC unroll 16
    for (int n = 0; n < 16; n++) {
        const uint8_t* s = w + 4 * n; const __m512i z = _mm512_load_si512(w + 64 + 64 * n);
        _mm512_store_si512(B + 128 * n, _mm512_shuffle_epi8(T(s[0], s[1]), _mm512_and_si512(z, lo)));
        _mm512_store_si512(B + 128 * n + 64, _mm512_shuffle_epi8(T(s[2], s[3]), _mm512_gf2p8affine_epi64_epi8(z, hi, 0)));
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

extern int PREFETCH;  // bytes ahead of the weight stream, to L1
// Quantized activations of a pass: q[step][token / 16][16 groups of 4 inputs][token % 16][4 inputs]; value = q * s[segment][token].
// A scale of its own for every segment of SEG steps keeps an outlier from costing the whole token its precision.
struct Act { int8_t* q; __m512 s[SEGMAX][MR / 16]; explicit Act(int Kmax) : q(huge<int8_t>((size_t)Kmax / 64 * XS)) {} };

// Y[m / 16][n][m % 16] = sum_k W8[n][k] x[k][m] for one panel. following: this thread's next panel, for prefetching.
// own: the panel belongs to this thread's range (and so to its feed), i.e. it was not stolen.
inline void gemm_panel(const uint8_t* w, int steps, const Act& a, int M, __m512* Y, const uint8_t* following, bool own) {
    SPAN(0); constexpr int AHEAD = 2;  // tiles are loaded this many steps after they are stored, once the stores have left the store buffer
    alignas(64) int8_t ring[4][2048]; alignas(64) int32_t C[2][4][256]; const size_t end = (size_t)steps * STEP; const int G = M > 16 ? 2 : 1;
#ifdef CHECK_FEED
    if (own && FEED.total && LEAD) { long at = FEED.reg[FEED.r].start + FEED.off - FEED.lead; if (at < 0) at += FEED.total; int q = 0; while (q + 1 < (int)FEED.reg.size() && FEED.reg[q + 1].start <= at) q++; if (FEED.reg[q].p + (at - FEED.reg[q].start) != w) die("feed out of step"); }
#endif
    tiles_for(M); _tile_zero(0); _tile_zero(1); if (M > 16) { _tile_zero(2); _tile_zero(3); }
    for (int k = 0; k < steps + AHEAD; k++) {
        if (k < steps) {
            size_t at = (size_t)k * STEP + PREFETCH; const uint8_t* pf = at < end ? w + at : following + (at - end);
            for (int l = 0; l < STEP; l += 64) _mm_prefetch(pf + l, _MM_HINT_T0);
            if (own) { FEED.used(STEP); FEED.hold(); }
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
// Cache of one layer. K in blocks of 32 slots, transposed ([head][slot / 32][dim][slot % 32]); V by slot. fp16.
struct KV {
    static constexpr int H = 4, D = 128; int cap = 0; f16 *K = nullptr, *V = nullptr;
    void init(int c) { cap = (c + 31) / 32 * 32; K = huge<f16>((size_t)H * cap * D); V = huge<f16>((size_t)H * cap * D); }
    f16* k(int h, int s) { return K + ((size_t)h * cap + s / 32 * 32) * D + s % 32; }  // stride 32 between dims
    f16* v(int h, int s) { return V + ((size_t)h * cap + s) * D; }
    void put(int h, int s, const float* kf, const float* vf) { f16 *a = k(h, s), *b = v(h, s); for (int d = 0; d < D; d++) a[d * 32] = (f16)kf[d], b[d] = (f16)vf[d]; }
    void put_k(int h, int s, int n, int d, __m512 x) {  // key dimension d of tokens s .. s + n - 1
        const __m256i v = _mm256_castph_si256(_mm512_cvtxps_ph(x)); const int o = s % 32, a = std::min(n, 32 - o); f16* p = k(h, s) + d * 32;
        _mm256_mask_storeu_epi16(p, (__mmask16)((1u << a) - 1), v);
        if (a < n) _mm256_mask_storeu_epi16(k(h, s + a) + d * 32, (__mmask16)((1u << (n - a)) - 1), _mm256_maskz_compress_epi16((__mmask16)(0xFFFFu << a), v));
    }
    void move(int h, int from, int to) { f16 *a = k(h, from), *b = k(h, to); for (int d = 0; d < D; d++) b[d * 32] = a[d * 32]; memcpy(v(h, to), v(h, from), D * 2); }
};
// 8 query rows of one kv head (q [8][128], already scaled) over slots [lo, hi). mask(r, scores) edits the scores of row r
// (scores[i] belongs to slot lo32 + i, lo32 = lo rounded down to 32). out[r] += p V.
template <class Mask> void attend8(KV& kv, int h, const f16* q, int R, int lo, int hi, Mask mask, float* const* out) {
    SPAN(2); const int b0 = lo / 32, b1 = (hi + 31) / 32, L = (b1 - b0) * 32;
    static thread_local f16* s = huge<f16>(8 * 65536);
    for (int b = b0; b < b1; b++) {
        FEED.go(); const f16* K = kv.K + ((size_t)h * kv.cap + b * 32) * KV::D; __m512h a[8]; for (auto& x : a) x = _mm512_setzero_ph();
        for (int d = 0; d < KV::D; d++) { const __m512h kd = _mm512_load_ph(K + d * 32);
#pragma GCC unroll 8
            for (int r = 0; r < 8; r++) a[r] = _mm512_fmadd_ph(kd, _mm512_set1_ph(q[r * KV::D + d]), a[r]); }
        for (int r = 0; r < 8; r++) _mm512_storeu_ph(s + r * L + (b - b0) * 32, a[r]);
    }
    static thread_local float* f = huge<float>(65536);
    for (int r = 0; r < R; r++) {
        f16* sr = s + r * L; mask(r, sr, b0 * 32, L);
        __m512 m = _mm512_set1_ps(-INFINITY);
        for (int i = 0; i < L; i += 16) { __m512 x = _mm512_cvtxph_ps(_mm256_loadu_ph(sr + i)); m = _mm512_max_ps(m, x); }
        const __m512 mx = _mm512_set1_ps(_mm512_reduce_max_ps(m)); __m512 z = _mm512_setzero_ps();
        for (int i = 0; i < L; i += 16) { __m512 x = _mm512_sub_ps(_mm512_cvtxph_ps(_mm256_loadu_ph(sr + i)), mx);
            __m512 e = _mm512_maskz_mov_ps(_mm512_cmp_ps_mask(x, _mm512_set1_ps(-20.f), _CMP_GT_OQ), exp512(x)); z = _mm512_add_ps(z, e); _mm512_storeu_ps(f + i, e); }
        const __m512 iz = _mm512_set1_ps(1 / _mm512_reduce_add_ps(z));
        for (int i = 0; i < L; i += 16) _mm256_storeu_ph(sr + i, _mm512_cvtxps_ph(_mm512_mul_ps(_mm512_loadu_ps(f + i), iz)));
    }
    for (int r = R; r < 8; r++) memset(s + r * L, 0, L * 2);
    const f16* V = kv.v(h, b0 * 32);
    for (int half = 0; half < 2; half++) {
        __m512h a[8][2]; for (auto& x : a) x[0] = x[1] = _mm512_setzero_ph();
        for (int j = 0; j < L; j++) { const __m512h v0 = _mm512_load_ph(V + j * 128 + half * 64), v1 = _mm512_load_ph(V + j * 128 + half * 64 + 32);
#pragma GCC unroll 8
            for (int r = 0; r < 8; r++) { const __m512h p = _mm512_set1_ph(s[r * L + j]); a[r][0] = _mm512_fmadd_ph(p, v0, a[r][0]); a[r][1] = _mm512_fmadd_ph(p, v1, a[r][1]); } }
        for (int r = 0; r < R; r++) for (int z = 0; z < 2; z++) {
            _mm512_storeu_ps(out[r] + half * 64 + z * 32, _mm512_cvtxph_ps(_mm256_castsi256_ph(_mm512_castsi512_si256(_mm512_castph_si512(a[r][z])))));
            _mm512_storeu_ps(out[r] + half * 64 + z * 32 + 16, _mm512_cvtxph_ps(_mm256_castsi256_ph(_mm512_extracti64x4_epi64(_mm512_castph_si512(a[r][z]), 1))));
        }
    }
}
