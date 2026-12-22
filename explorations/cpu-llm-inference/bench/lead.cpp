// Prefetch policies for the real kernel on DRAM weights (1.1 GB, fresh region per measurement), 4 threads, 16 tokens.
// policy "fixed d": 17 lines per step, d bytes ahead. policy "gain b, cap c": b lines per step from a cursor that may run up to c bytes ahead.
#include <chrono>
#include "../src/kern.h"
int PREFETCH = 0, PREFETCH2 = 0; static int B = 0; static long CAP = 0; static int HINT = 1, NEARP = 2176;
static thread_local const uint8_t* cur = nullptr;
template <int hint> static inline __attribute__((always_inline)) void run_panel(const uint8_t* w, int steps, const Act& a, __m512* Y) {
    constexpr int AHEAD = 2; alignas(64) int8_t ring[4][2048]; alignas(64) int32_t C[2][256]; tiles_for(16); _tile_zero(0); _tile_zero(1);
    for (int k = 0; k < steps + AHEAD; k++) {
        if (k < steps) { const uint8_t* p = w + (size_t)k * STEP;
            if (NEARP) for (int l = 0; l < STEP; l += 64) _mm_prefetch(p + NEARP + l, _MM_HINT_T0);
            if (cur < p + 4352 || cur > p + CAP + 65536) cur = p + 4352;
            if (cur < p + CAP) { const uint8_t* q = cur; for (int l = 0; l < B; l++) _mm_prefetch(q + l * 64, hint == 1 ? _MM_HINT_T1 : _MM_HINT_T0); cur += B * 64; }
            unpack_step(p, ring[k & 3]); }
        if (k < AHEAD) continue;
        const int j = k - AHEAD; const int8_t *b = ring[j & 3];
        _tile_loadd(4, b, 64); _tile_loadd(5, b + 1024, 64); _tile_loadd(6, a.q + (size_t)j * XS, 64); _tile_dpbssd(0, 4, 6); _tile_dpbssd(1, 5, 6);
    }
    _tile_stored(0, C[0], 64); _tile_stored(1, C[1], 64); for (int n = 0; n < 32; n++) Y[n] = _mm512_cvtepi32_ps(_mm512_load_si512(C[n / 16] + n % 16 * 16));
}
int main() {
    const int K = 2048, T = 4, PT = 8192, n = 256; Mat big = pack(T * PT * 32, K, [&](int, Q4Row& r) { r.d.assign(K / 32, .01f); r.q.assign(K, 3); return true; });
    Team tm(T); std::vector<Act*> a; for (int i = 0; i < T; i++) a.push_back(new Act(K));
    struct C { int b; long cap; int hint, near; }; std::vector<C> cs{{0, 0, 0, 0}, {-1, 17408, 0, 0}, {-1, 34816, 0, 0}};
    for (int near : {0, 2176}) for (int b : {18, 20, 24, 34}) for (long cap : {32l << 10, 128l << 10, 384l << 10}) cs.push_back({b, cap, 1, near}); for (int b : {20, 34}) cs.push_back({b, 128l << 10, 0, 0});
    std::vector<std::vector<double>> r(cs.size());
    for (int rep = 0; rep < 15; rep++) for (size_t i = 0; i < cs.size(); i++) { const C c = cs[i]; const int off = (int)((rep * cs.size() + i) * n % PT); B = c.b; CAP = c.cap; NEARP = c.near; PREFETCH = 4352; PREFETCH2 = c.cap;
        auto t0 = std::chrono::steady_clock::now();
        tm.run([&](int t) { __m512 Y[64]; __m512i s = _mm512_setzero_si512(); cur = nullptr;
            if (!c.b) { const uint8_t *q = big.panel(t * PT + off), *e = q + n * big.panel_bytes(); for (; q < e; q += 64) { _mm_prefetch(q + 17408, _MM_HINT_T1); s = _mm512_xor_si512(s, _mm512_load_si512(q)); } asm volatile("" :: "v"(s)); }
            else for (int p = 0; p < n; p++) { const uint8_t* w = big.panel(t * PT + off + p); if (c.b < 0) gemm_panel(w, K / 64, *a[t], 16, Y, w + big.panel_bytes()); else if (c.hint) run_panel<1>(w, K / 64, *a[t], Y); else run_panel<0>(w, K / 64, *a[t], Y); } });
        r[i].push_back((double)n * T * big.panel_bytes() / std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() / 1e9); }
    for (size_t i = 0; i < cs.size(); i++) { std::sort(r[i].begin(), r[i].end()); const C c = cs[i]; if (!c.b) printf("just reading             "); else if (c.b < 0) printf("fixed %6ld             ", c.cap); else printf("gain %2d, cap %4ld KB, t%d, near %4d", c.b, c.cap >> 10, c.hint, c.near);
        printf(": median %5.1f GB/s, best quarter %5.1f\n", r[i][7], r[i][11]); }
}
