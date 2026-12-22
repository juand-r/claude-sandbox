// Can reading ahead overlap better with the arithmetic? The N4 kernel on weights from memory with: every `stride`-th line prefetched
// `dist` bytes ahead (a neighbour or stream prefetcher may bring the others), and optionally a second panel processed in turn (two streams).
#include <chrono>
#include "../src/kern.h"
int PREFETCH = 0, PREFETCH2 = 0;
using C = std::chrono::steady_clock;
template <int NP> static void kernel(const uint8_t* const* w, int steps, const Act& a, __m512* Y, int dist, int stride, int hint, int AHEAD) {  // 16 tokens, NP panels in turn
    alignas(64) static thread_local uint8_t ring[NP][16][1024]; alignas(64) int32_t c[2][256]; const __m512i lo = _mm512_set1_epi8(15); tiles_for(32);  // all eight tiles
    for (int i = 0; i < 4; i++) switch (i) { case 0: _tile_zero(0); break; case 1: _tile_zero(1); break; case 2: _tile_zero(2); break; default: _tile_zero(3); }
    auto at = [&](int k) { return (size_t)k * 1024 + (k / SEG + 1) * 128; }; const __m512 one = _mm512_set1_ps(1);
    auto fin = [&](int p) { for (int i = 0; i < 16; i++) { const __m512i L = _mm512_load_si512(c[0] + 16 * i), U = _mm512_srai_epi32(_mm512_sub_epi32(_mm512_load_si512(c[1] + 16 * i), L), 4); Y[p * 32 + 2 * i] = _mm512_fmadd_ps(_mm512_cvtepi32_ps(L), one, Y[p * 32 + 2 * i]); Y[p * 32 + 2 * i + 1] = _mm512_fmadd_ps(_mm512_cvtepi32_ps(U), one, Y[p * 32 + 2 * i + 1]); } };
    for (int k = 0; k < steps + AHEAD; k++) {
        if (k < steps) for (int p = 0; p < NP; p++) { const uint8_t* b = w[p] + at(k);
            if (dist) for (int l = 0; l < 1024; l += 64 * stride) { if (hint == 0) _mm_prefetch(b + dist + l, _MM_HINT_T0); else if (hint == 1) _mm_prefetch(b + dist + l, _MM_HINT_T1); else _mm_prefetch(b + dist + l, _MM_HINT_NTA); }
#pragma GCC unroll 16
            for (int i = 0; i < 16; i++) _mm512_store_si512(ring[p][k & 15] + 64 * i, _mm512_and_si512(_mm512_load_si512(b + 64 * i), lo)); }
        if (k < AHEAD) continue; const int j = k - AHEAD; _tile_loadd(6, a.q + (size_t)j * XS, 64);
        _tile_loadd(4, w[0] + at(j), 64); _tile_loadd(5, ring[0][j & 15], 64); _tile_dpbusd(0, 5, 6); _tile_dpbusd(1, 4, 6);
        if (NP > 1) { _tile_loadd(4, w[1] + at(j), 64); _tile_loadd(5, ring[1][j & 15], 64); _tile_dpbusd(2, 5, 6); _tile_dpbusd(3, 4, 6); }
        if ((j + 1) % SEG) continue; _tile_stored(0, c[0], 64); _tile_stored(1, c[1], 64); _tile_zero(0); _tile_zero(1); fin(0);
        if (NP > 1) { _tile_stored(2, c[0], 64); _tile_stored(3, c[1], 64); _tile_zero(2); _tile_zero(3); fin(1); }
    }
}
int main(int argc, char** argv) {
    const int T = 4, K = 1024, steps = K / 64; const size_t pb = (size_t)steps / SEG * N4SEG, n = 2000, all = 60000; uint8_t* big = huge<uint8_t>(pb * all * T); Team tm(T);
    std::vector<Act*> a; for (int i = 0; i < T; i++) { a.push_back(new Act(K)); for (auto& s : a[i]->s) s[0] = s[1] = _mm512_set1_ps(1); } tm.run([&](int t) { memset(big + pb * all * t, 0x37, pb * all); });
    struct V { int np, dist, stride, hint, ahead; }; std::vector<V> v = {{0, 0, 1, 0, 0}, {1, 0, 1, 0, 2}, {1, 0, 1, 0, 6}, {2, 0, 1, 0, 2}};
    for (int h : {0, 1, 2}) for (int d : {2048, 4096, 8192, 16384}) for (int s : {1, 2, 4}) v.push_back({1, d, s, h, 2}); for (int d : {2048, 4096, 8192}) for (int s : {1, 2}) v.push_back({2, d, s, 0, 2});
    std::vector<std::vector<double>> r(v.size()); size_t off = 0;
    for (int rep = 0; rep < 31; rep++) for (size_t i = 0; i < v.size(); i++) { const V x = v[i]; off = (off + n) % (all - 2 * n); auto t0 = C::now();
        tm.run([&](int t) { __m512 Y[64]; for (auto& y : Y) y = _mm512_setzero_ps(); const uint8_t* b = big + pb * (all * t + off); __m512i s = _mm512_setzero_si512();
            if (x.np == 0) { for (size_t o = 0; o < n * pb; o += 256) for (int j = 0; j < 4; j++) s = _mm512_xor_si512(s, _mm512_load_si512(b + o + 64 * j)); asm volatile("" :: "v"(s)); }
            else if (x.np == 1) for (size_t p = 0; p < n; p++) { const uint8_t* w[1] = {b + p * pb}; kernel<1>(w, steps, *a[t], Y, x.dist, x.stride, x.hint, x.ahead); }
            else for (size_t p = 0; p < n; p += 2) { const uint8_t* w[2] = {b + p * pb, b + (p + 1) * pb}; kernel<2>(w, steps, *a[t], Y, x.dist ? x.dist + pb : 0, x.stride, x.hint, x.ahead); } });
        r[i].push_back((double)n * pb * T / std::chrono::duration<double>(C::now() - t0).count() / 1e9); }
    const char* hn[] = {"T0", "T1", "NTA"}; for (size_t i = 0; i < v.size(); i++) { std::sort(r[i].begin(), r[i].end()); if (!v[i].np) printf("plain reading                                       "); else printf("%d panel(s), %5d ahead, every %d lines, %-3s, ring %d ", v[i].np, v[i].dist, v[i].stride, v[i].dist ? hn[v[i].hint] : "", v[i].ahead); printf(": median %5.1f, 90%% %5.1f GB/s\n", r[i][15], r[i][28]); }
}
