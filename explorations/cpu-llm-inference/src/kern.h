// Kernels: 4-bit weight format "P4", its AMX matrix multiply, float helpers, thread team.
//
// P4 format. A matrix is N outputs x K inputs, cut into panels of 32 outputs. A panel is a sequence of steps,
// one per 64 inputs, each 17 cache lines (1088 bytes for 2048 weights = 4.25 bits per weight):
//     64 bytes   signed scale bytes b[tile 0..1][block 0..1][16 outputs]     (a block is 32 inputs)
//   1024 bytes   codes q in [-8, 7], two's complement nibbles
// A weight is  w = rs[n] * round(q * b / 8),  rs = one float per output. So the per-block scales of Q4_0 are folded
// into 8-bit integers while unpacking, and one int32 accumulator runs over the whole row. The unpacking cost does
// not depend on how many token rows are multiplied, which is what makes verifying many drafted tokens cheap.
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

template <class T> T* huge(size_t n) {  // zeroed, 2 MB aligned, transparent huge pages
    size_t bytes = (n * sizeof(T) + (4 << 20)) & ~(size_t)((2 << 20) - 1);
    char* b = (char*)mmap(nullptr, bytes + (2 << 20), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (b == MAP_FAILED) die("out of memory");
    b = (char*)(((uintptr_t)b + (2 << 20) - 1) & ~(uintptr_t)((2 << 20) - 1));
    madvise(b, bytes, MADV_HUGEPAGE); return (T*)b;
}

// ------------------------------------------------------------------------------------------------ threads
// A fixed team. run(f) executes f(tid) on every thread; inside, bar() is a barrier and dyn() a dynamic loop.
// Dynamic scheduling matters here: neighbours' load makes one vCPU 2-3x slower than another at times.
struct Team {
    int T; std::function<void(int)> job; std::vector<std::thread> th;
    alignas(64) std::atomic<int> cnt{0}; alignas(64) std::atomic<int> ep{0}; alignas(64) std::atomic<int> next{0};
    alignas(64) std::atomic<int> jobs{0}; alignas(64) std::atomic<int> done{0}; std::atomic<bool> quit{false};
    static void pin(int c) { cpu_set_t s; CPU_ZERO(&s); CPU_SET(c, &s); pthread_setaffinity_np(pthread_self(), sizeof s, &s); }
    explicit Team(int T) : T(T) {
        if (syscall(SYS_arch_prctl, 0x1023, 18)) die("the kernel refused AMX");
        pin(0);
        for (int i = 1; i < T; i++) th.emplace_back([this, i] {
            pin(i); int seen = 0;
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
        int e = ep.load(std::memory_order_relaxed);
        if (cnt.fetch_add(1, std::memory_order_acq_rel) + 1 == T) { cnt.store(0, std::memory_order_relaxed); next.store(0, std::memory_order_relaxed); ep.store(e + 1, std::memory_order_release); }
        else while (ep.load(std::memory_order_acquire) == e) _mm_pause();
    }
    // f(i, following i) for i in [0, n), claimed one ahead so that f can prefetch the start of its next item. Ends with a barrier.
    template <class F> void dyn(int n, F f) {
        int i = next.fetch_add(1, std::memory_order_relaxed);
        if (i < n) for (int j; i < n; i = j) { j = next.fetch_add(1, std::memory_order_relaxed); f(i, j < n ? j : i); }
        bar();
    }
};

// ------------------------------------------------------------------------------------------------ P4 matrices
struct Mat {
    int N = 0, K = 0;                  // N is padded to a multiple of 32
    uint8_t* w = nullptr; float* rs = nullptr;
    std::vector<float> ics;            // 1 / input scale per 32 inputs (activation balancing), empty = all ones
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

// row(n, out) fills output n, or returns false for a padding row. cs: input scale per 32 inputs (may be empty).
inline Mat pack(int N, int K, const std::function<bool(int, Q4Row&)>& row, const std::vector<float>& cs = {}) {
    Mat m; m.N = (N + PN - 1) / PN * PN; m.K = K; if (K % 64) die("K must be a multiple of 64");
    m.w = huge<uint8_t>(m.panels() * m.panel_bytes()); m.rs = huge<float>(m.N);
    if (!cs.empty()) { m.ics.resize(K / 32); for (int b = 0; b < K / 32; b++) m.ics[b] = 1 / cs[b]; }
    std::atomic<int> nx{0}; std::vector<std::thread> th;
    for (int t = 0; t < 4; t++) th.emplace_back([&] {
        Q4Row r;
        for (int p; (p = nx++) < m.panels();) for (int n = 0; n < PN; n++) {
            uint8_t* w = m.w + p * m.panel_bytes();
            if (p * PN + n >= N || !row(p * PN + n, r)) { m.rs[p * PN + n] = 0; continue; }
            float dm = 0; for (int b = 0; b < K / 32; b++) { if (!cs.empty()) r.d[b] *= cs[b]; dm = std::max(dm, fabsf(r.d[b])); }
            m.rs[p * PN + n] = dm * 8 / 127; const int tile = n / 16, o = n % 16;
            for (int b = 0; b < K / 32; b++) {
                uint8_t* s = w + b / 2 * STEP; const int blk = b % 2;
                ((int8_t*)s)[tile * 32 + blk * 16 + o] = dm ? (int8_t)lrintf(r.d[b] / dm * 127) : 0;
                for (int i = 0; i < 32; i++) {  // i / 4: tile row within the block; byte = 4 o + i % 4 of that row's 64
                    const int tr = i / 4, byte = 4 * o + i % 4, lane = byte / 16, j = byte % 8, hi = byte / 8 % 2;
                    uint16_t* z = (uint16_t*)(s + 64 + (tile * 8 + blk * 4 + tr / 2) * 64) + lane * 8 + j;
                    *z |= (uint16_t)(r.q[b * 32 + i] & 15) << (8 * (tr % 2) + 4 * hi);
                }
            }
        }
    });
    for (auto& x : th) x.join();
    return m;
}

struct ScaleIdx { __m512i v[4][2]; };  // [tile * 2 + block][low / high nibble]: scale byte -> high byte of each word
inline const ScaleIdx& scale_idx() {
    static const ScaleIdx s = [] { ScaleIdx r; for (int c = 0; c < 4; c++) for (int h = 0; h < 2; h++) {
        alignas(64) uint8_t b[64] = {}; for (int w = 0; w < 32; w++) b[2 * w + 1] = c * 16 + (w / 8) * 4 + 2 * h + (w % 8) / 4;
        r.v[c][h] = _mm512_load_si512(b); } return r; }();
    return s;
}

// one step (64 inputs x 32 outputs) to two AMX weight tiles of int8
static inline __attribute__((always_inline)) void unpack_step(const uint8_t* w, int8_t* B, const ScaleIdx& ix) {
    const __m512i sb = _mm512_load_si512(w), n1 = _mm512_set1_epi16(0x00F0), n2 = _mm512_set1_epi16(0x0F00), n3 = _mm512_set1_epi16((short)0xF000);
    const __mmask64 odd = 0xAAAAAAAAAAAAAAAAull;
    w += 64;
    for (int c = 0; c < 4; c++) {
        const __m512i s0 = _mm512_srai_epi16(_mm512_maskz_permutexvar_epi8(odd, ix.v[c][0], sb), 8);
        const __m512i s1 = _mm512_srai_epi16(_mm512_maskz_permutexvar_epi8(odd, ix.v[c][1], sb), 8);
#pragma GCC unroll 4
        for (int t = 0; t < 4; t++, w += 64, B += 128) {
            const __m512i z = _mm512_load_si512(w);
            const __m512i r0 = _mm512_mulhrs_epi16(_mm512_slli_epi16(z, 12), s0);
            const __m512i r1 = _mm512_mulhrs_epi16(_mm512_slli_epi16(_mm512_and_si512(z, n1), 8), s1);
            const __m512i r2 = _mm512_mulhrs_epi16(_mm512_slli_epi16(_mm512_and_si512(z, n2), 4), s0);
            const __m512i r3 = _mm512_mulhrs_epi16(_mm512_and_si512(z, n3), s1);
            _mm512_store_si512(B, _mm512_packs_epi16(r0, r1)); _mm512_store_si512(B + 64, _mm512_packs_epi16(r2, r3));
        }
    }
}

struct alignas(64) TileCfg { uint8_t palette = 1, start = 0, rsv[14] = {}; uint16_t colsb[16] = {}; uint8_t rows[16] = {}; };
static thread_local int tile_m0 = -1, tile_m1 = -1;
inline void tiles_for(int M) {  // tiles 0, 1, 4: rows 0..15 of the batch; 2, 3, 5: rows 16..31; 6, 7: weights
    const int m0 = std::min(M, 16), m1 = std::max(M - 16, 1);
    if (m0 == tile_m0 && m1 == tile_m1) return;
    TileCfg c; for (int i = 0; i < 8; i++) c.colsb[i] = 64;
    c.rows[0] = c.rows[1] = c.rows[4] = m0; c.rows[2] = c.rows[3] = c.rows[5] = m1; c.rows[6] = c.rows[7] = 16;
    _tile_loadconfig(&c); tile_m0 = m0; tile_m1 = m1;
}

extern int PREFETCH;  // bytes ahead of the weight stream
// C[m][n] = sum_k X[m][k] W8[n][k] for one panel. X: [step][row][64]. following: the panel this thread takes next.
inline void gemm_panel(const uint8_t* w, int steps, const int8_t* X, int M, int32_t* C, const uint8_t* following) {
    constexpr int AHEAD = 2;  // tiles are loaded this many steps after they are stored, once the stores have left the store buffer
    alignas(64) int8_t ring[4][2048]; const ScaleIdx ix = scale_idx(); const size_t end = (size_t)steps * STEP;
    tiles_for(M); _tile_zero(0); _tile_zero(1); if (M > 16) { _tile_zero(2); _tile_zero(3); }
    for (int k = 0; k < steps + AHEAD; k++) {
        if (k < steps) {
            size_t at = (size_t)k * STEP + PREFETCH; const uint8_t* pf = at < end ? w + at : following + (at - end);
            for (int l = 0; l < STEP; l += 64) _mm_prefetch(pf + l, _MM_HINT_T0);
            unpack_step(w + (size_t)k * STEP, ring[k & 3], ix);
        }
        if (k >= AHEAD) {
            const int j = k - AHEAD; const int8_t *B = ring[j & 3], *A = X + (size_t)j * XS;
            _tile_loadd(6, B, 64); _tile_loadd(7, B + 1024, 64);
            _tile_loadd(4, A, 64); _tile_dpbssd(0, 4, 6); _tile_dpbssd(1, 4, 7);
            if (M > 16) { _tile_loadd(5, A + 1024, 64); _tile_dpbssd(2, 5, 6); _tile_dpbssd(3, 5, 7); }
        }
    }
    _tile_stored(0, C, 128); _tile_stored(1, C + 16, 128);
    if (M > 16) { _tile_stored(2, C + 16 * 32, 128); _tile_stored(3, C + 16 * 32 + 16, 128); }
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

// Quantized activations of a pass: q[step][row][64] int8 (value = q * s[row] * balance).
struct Act { int8_t* q; float s[MR]; explicit Act(int Kmax) : q(huge<int8_t>((size_t)Kmax / 64 * XS)) {} };
extern std::vector<float>* CALIB;  // when set, quantize() records max |x| per 32 inputs here
static inline void quantize(const float* x, int K, const std::vector<float>& ics, Act& a, int row) {
    __m512 mx = _mm512_setzero_ps(); const bool bal = !ics.empty();
    for (int b = 0; b < K / 32; b++) {
        __m512 u = _mm512_loadu_ps(x + b * 32), v = _mm512_loadu_ps(x + b * 32 + 16);
        __m512 m = _mm512_max_ps(_mm512_abs_ps(u), _mm512_abs_ps(v));
        if (bal) m = _mm512_mul_ps(m, _mm512_set1_ps(ics[b]));
        mx = _mm512_max_ps(mx, m);
    }
    const float s = std::max(_mm512_reduce_max_ps(mx), 1e-20f) / 127; a.s[row] = s;
    for (int b = 0; b < K / 32; b++) {
        const __m512 f = _mm512_set1_ps((bal ? ics[b] : 1.f) / s);
        __m128i u = _mm512_cvtsepi32_epi8(_mm512_cvtps_epi32(_mm512_mul_ps(_mm512_loadu_ps(x + b * 32), f)));
        __m128i v = _mm512_cvtsepi32_epi8(_mm512_cvtps_epi32(_mm512_mul_ps(_mm512_loadu_ps(x + b * 32 + 16), f)));
        int8_t* o = a.q + (size_t)(b / 2) * XS + row * 64 + (b % 2) * 32; _mm_store_si128((__m128i*)o, u); _mm_store_si128((__m128i*)(o + 16), v);
    }
}
static inline void to_f32(const int32_t* c, const float* rs, float s, float* y) {  // 32 outputs of one row
    const __m512 v = _mm512_set1_ps(s);
    _mm512_storeu_ps(y, _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_load_si512(c)), _mm512_mul_ps(v, _mm512_load_ps(rs))));
    _mm512_storeu_ps(y + 16, _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_load_si512(c + 16)), _mm512_mul_ps(v, _mm512_load_ps(rs + 16))));
}

// ------------------------------------------------------------------------------------------------ attention
// Cache of one layer. K in blocks of 32 slots, transposed ([head][slot / 32][dim][slot % 32]); V by slot. fp16.
struct KV {
    static constexpr int H = 4, D = 128; int cap = 0; f16 *K = nullptr, *V = nullptr;
    void init(int c) { cap = (c + 31) / 32 * 32; K = huge<f16>((size_t)H * cap * D); V = huge<f16>((size_t)H * cap * D); }
    f16* k(int h, int s) { return K + ((size_t)h * cap + s / 32 * 32) * D + s % 32; }  // stride 32 between dims
    f16* v(int h, int s) { return V + ((size_t)h * cap + s) * D; }
    void put(int h, int s, const float* kf, const float* vf) { f16 *a = k(h, s), *b = v(h, s); for (int d = 0; d < D; d++) a[d * 32] = (f16)kf[d], b[d] = (f16)vf[d]; }
    void move(int h, int from, int to) { f16 *a = k(h, from), *b = k(h, to); for (int d = 0; d < D; d++) b[d * 32] = a[d * 32]; memcpy(v(h, to), v(h, from), D * 2); }
};
// 8 query rows of one kv head (q [8][128], already scaled) over slots [lo, hi). mask(r, scores) edits the scores of row r
// (scores[i] belongs to slot lo32 + i, lo32 = lo rounded down to 32). out[r] += p V.
template <class Mask> void attend8(KV& kv, int h, const f16* q, int R, int lo, int hi, Mask mask, float* const* out) {
    const int b0 = lo / 32, b1 = (hi + 31) / 32, L = (b1 - b0) * 32;
    static thread_local f16* s = huge<f16>(8 * 65536);
    for (int b = b0; b < b1; b++) {
        const f16* K = kv.K + ((size_t)h * kv.cap + b * 32) * KV::D; __m512h a[8]; for (auto& x : a) x = _mm512_setzero_ph();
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
