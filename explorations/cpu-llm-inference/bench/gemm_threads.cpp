// The real kernel on 4 threads: weights resident in L2 (compute limit) against weights streamed from DRAM, for several prefetch settings.
#include <chrono>
#include "../src/kern.h"
int PREFETCH = 4352, PREFETCH2 = 17408;
int main() {
    const int K = 2048, T = 4, PT = 8192; Mat big  /* 285 MB per thread: must exceed the 260 MB L3 in total by far */ = pack(T * PT * 32, K, [&](int, Q4Row& r) { r.d.assign(K / 32, .01f); r.q.assign(K, 3); return true; });
    Team tm(T); std::vector<Act*> a; for (int i = 0; i < T; i++) { a.push_back(new Act(K)); for (auto& s : a[i]->s) s[0] = s[1] = _mm512_set1_ps(1); }
    struct C { bool l2; int M, p1, p2; }; std::vector<C> cs;
    for (int M : {16, 32}) { cs.push_back({true, M, 0, 0}); cs.push_back({true, M, 4352, 17408}); for (int p1 : {0, 1088, 2176, 4352, 8704}) for (int p2 : {0, 8704, 17408, 34816}) cs.push_back({false, M, p1, p2}); cs.push_back({false, 0, 0, 0}); cs.push_back({false, 0, 0, 17408}); }
    std::vector<std::vector<double>> r(cs.size());
    for (int rep = 0; rep < 9; rep++) for (size_t i = 0; i < cs.size(); i++) { const C c = cs[i]; PREFETCH = c.p1; PREFETCH2 = c.p2; const int n = c.l2 ? 32 : 512, off = c.l2 ? 0 : (int)((rep * cs.size() + i) * 512 % PT); double t = 0;
        if (c.l2) tm.run([&](int t) { __m512 Y[64]; for (int p = 0; p < n; p++) gemm_panel(big.panel(t * PT + p), K / 64, *a[t], c.M, Y, big.panel(t * PT + p)); });
        auto t0 = std::chrono::steady_clock::now(); const int R = c.l2 ? 8 : 1;
        if (!c.M) tm.run([&](int t) { __m512i s = _mm512_setzero_si512(); const uint8_t *a = big.panel(t * PT + off), *b = a + n * big.panel_bytes(); for (; a < b; a += 64) { if (c.p2) _mm_prefetch(a + c.p2, _MM_HINT_T1); s = _mm512_xor_si512(s, _mm512_load_si512(a)); } asm volatile("" :: "v"(s)); });
        else tm.run([&](int t) { __m512 Y[64]; for (int z = 0; z < R; z++) for (int p = 0; p < n; p++) gemm_panel(big.panel(t * PT + off + p), K / 64, *a[t], c.M, Y, big.panel(t * PT + off + (p + 1) % n)); });
        t = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); r[i].push_back((double)R * n * T * big.panel_bytes() / t / 1e9); }
    for (size_t i = 0; i < cs.size(); i++) { std::sort(r[i].begin(), r[i].end()); if (!cs[i].M) printf("just reading: "); printf("%2d tokens, weights in %s, prefetch %4d + %5d: median %5.1f GB/s, max %5.1f\n", cs[i].M, cs[i].l2 ? "L2  " : "DRAM", cs[i].p1, cs[i].p2, r[i][4], r[i][8]); }
}
