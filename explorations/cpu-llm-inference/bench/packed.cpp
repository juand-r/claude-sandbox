// Two ways to multiply 4-bit weights on AMX, 4 threads, weights in L2 / a 200 MB set / DRAM:
//   P4: scales per 32 weights; every weight is unpacked and scaled by table lookup before the multiply (kern.h, gemm_panel).
//   N4: scales per output and 512 inputs; byte = lo + 16 hi. The tile unit multiplies the packed bytes as they are, giving S = L + 16 H, and
//       the masked bytes, giving L. Then H = (S - L) / 16, exactly, in integers. One AND per 128 weights is all the unpacking there is.
#include <chrono>
#include "../src/kern.h"
int PREFETCH = 4352, PREFETCH2 = 17408;
constexpr int S4 = 1024, SEGB = SEG * S4 + 128;  // bytes per step; per segment: 32 float scales, then SEG steps
static inline void gemm_n4(const uint8_t* w, int steps, const Act& a, const __m512i (*sum)[2], int M, __m512* Y, const uint8_t* following) {
    constexpr int AHEAD = 2; alignas(64) uint8_t ring[4][1024]; alignas(64) int32_t C[4][256]; const __m512i lo = _mm512_set1_epi8(15); const int G = M > 16 ? 2 : 1; const size_t end = (size_t)steps / SEG * SEGB; tiles_for(M);
    _tile_zero(0); _tile_zero(1); if (G > 1) { _tile_zero(2); _tile_zero(3); }
    auto at = [&](int k) { return w + (size_t)k * S4 + (k / SEG + 1) * 128; };
    for (int k = 0; k < steps + AHEAD; k++) {
        if (k < steps) { const uint8_t* p = at(k); size_t o = p - w;
            for (int d : {PREFETCH, PREFETCH2}) if (d) { const uint8_t* q = o + d < end ? p + d : following + (o + d - end); if (d == PREFETCH) for (int l = 0; l < S4; l += 64) _mm_prefetch(q + l, _MM_HINT_T0); else for (int l = 0; l < S4; l += 64) _mm_prefetch(q + l, _MM_HINT_T1); }
#pragma GCC unroll 16
            for (int i = 0; i < 16; i++) _mm512_store_si512(ring[k & 3] + 64 * i, _mm512_and_si512(_mm512_load_si512(p + 64 * i), lo)); }
        if (k < AHEAD) continue;
        const int j = k - AHEAD; const int8_t* A = a.q + (size_t)j * XS; _tile_loadd(4, at(j), 64); _tile_loadd(5, ring[j & 3], 64); _tile_loadd(6, A, 64); _tile_dpbusd(0, 5, 6); _tile_dpbusd(1, 4, 6);
        if (G > 1) { _tile_loadd(7, A + 1024, 64); _tile_dpbusd(2, 5, 7); _tile_dpbusd(3, 4, 7); }
        if ((j + 1) % SEG) continue;
        const int z = j / SEG; const float* s = (const float*)(w + (size_t)z * SEGB);
        _tile_stored(0, C[0], 64); _tile_stored(1, C[1], 64); _tile_zero(0); _tile_zero(1); if (G > 1) { _tile_stored(2, C[2], 64); _tile_stored(3, C[3], 64); _tile_zero(2); _tile_zero(3); }
        for (int g = 0; g < G; g++) { const __m512 as = a.s[z][g]; const __m512i off = sum[z][g]; __m512* y = Y + 32 * g;
            for (int i = 0; i < 16; i++) { const __m512i L = _mm512_load_si512(C[2 * g] + 16 * i), B = _mm512_load_si512(C[2 * g + 1] + 16 * i), Hh = _mm512_srai_epi32(_mm512_sub_epi32(B, L), 4);
                const __m512 u = _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_sub_epi32(L, off)), as), v = _mm512_mul_ps(_mm512_cvtepi32_ps(_mm512_sub_epi32(Hh, off)), as);
                y[2 * i] = z ? _mm512_fmadd_ps(u, _mm512_set1_ps(s[2 * i]), y[2 * i]) : _mm512_mul_ps(u, _mm512_set1_ps(s[2 * i])); y[2 * i + 1] = z ? _mm512_fmadd_ps(v, _mm512_set1_ps(s[2 * i + 1]), y[2 * i + 1]) : _mm512_mul_ps(v, _mm512_set1_ps(s[2 * i + 1])); } }
    }
}
int main() {
    const int K = 1024, T = 4, PT = 16384, steps = K / 64; const size_t pn = (size_t)steps / SEG * SEGB, pp = (size_t)steps * STEP; uint8_t* big = huge<uint8_t>(pp * PT * T);  // 285 MB per thread
    Team tm(T); std::vector<Act*> a; static __m512i sum[T][SEGMAX][2] = {}; std::mt19937* rng = nullptr; for (int i = 0; i < T; i++) { a.push_back(new Act(K)); for (auto& s : a[i]->s) s[0] = s[1] = _mm512_set1_ps(1); }
    tm.run([&](int t) { memset(big + pp * PT * t, 0x37, pp * PT); });
    {   // correctness: random weights and activations against a plain loop
        uint32_t x = 1; auto rnd = [&] { x ^= x << 13; x ^= x >> 17; x ^= x << 5; return x; }; std::vector<uint8_t> raw(pn + 64); uint8_t* w = (uint8_t*)(((uintptr_t)raw.data() + 63) & ~63ull); for (size_t i = 0; i < pn; i++) w[i] = rnd();
        for (int z = 0; z < steps / SEG; z++) for (int n = 0; n < 32; n++) ((float*)(w + z * SEGB))[n] = 1 + rnd() % 7; for (size_t i = 0; i < (size_t)steps * XS; i++) a[0]->q[i] = (int)(rnd() % 255) - 127;
        for (int z = 0; z < steps / SEG; z++) for (int m = 0; m < 32; m++) { int s = 0; for (int k = z * SEG * 64; k < (z + 1) * SEG * 64; k++) s += a[0]->q[k / 64 * XS + m / 16 * 1024 + k % 64 / 4 * 64 + m % 16 * 4 + k % 4]; ((int*)&sum[0][z][m / 16])[m % 16] = 8 * s; }
        __m512 Y[64]; gemm_n4(w, steps, *a[0], sum[0], 32, Y, w); long bad = 0;
        for (int n = 0; n < 32; n++) for (int m = 0; m < 32; m++) { double y = 0; for (int k = 0; k < K; k++) { const int z = k / 64 / SEG; const uint8_t b = w[z * SEGB + 128 + (k / 64 % SEG) * S4 + n / 2 * 64 + k % 64]; y += (double)((float*)(w + z * SEGB))[n] * ((n % 2 ? b >> 4 : b & 15) - 8) * a[0]->q[k / 64 * XS + m / 16 * 1024 + k % 64 / 4 * 64 + m % 16 * 4 + k % 4]; }
            bad += fabs(((float*)&Y[m / 16 * 32 + n])[m % 16] - y) > 1e-6 * fabs(y) + 1e-3; } printf("wrong results: %ld of 1024\n", bad);
    }
    struct C { int fmt, M, set, p1, p2; }; std::vector<C> cs; const char* nm[] = {"L2    ", "220 MB", "DRAM  "};
    for (int M : {16, 32}) for (int set : {0, 1, 2}) for (int f : {0, 1}) cs.push_back({f, M, set, set ? 4352 : 0, set ? 17408 : 0});
    std::vector<std::vector<double>> r(cs.size());
    for (int rep = 0; rep < 9; rep++) for (size_t i = 0; i < cs.size(); i++) { const C c = cs[i]; PREFETCH = c.p1; PREFETCH2 = c.p2; const size_t pb = c.fmt ? pn : pp; const int n = c.set == 0 ? 48 : c.set == 1 ? 3300 : 4096, off = c.set == 2 ? (int)((rep * cs.size() + i) * 4096 % (PT - 4096)) : 0, R = c.set == 0 ? 40 : 1;
        auto go = [&](int t, int R) { __m512 Y[64]; const uint8_t* b = big + pp * PT * t + off * pb; for (int z = 0; z < R; z++) for (int p = 0; p < n; p++) { const uint8_t *w = b + p * pb, *f = b + (p + 1) % n * pb; if (c.fmt) gemm_n4(w, steps, *a[t], sum[t], c.M, Y, f); else gemm_panel(w, steps, *a[t], c.M, Y, f); } };
        if (c.set < 2) tm.run([&](int t) { go(t, 1); }); auto t0 = std::chrono::steady_clock::now(); tm.run([&](int t) { go(t, R); }); r[i].push_back((double)R * n * T * K * 32 / std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() / 1e9); }
    for (size_t i = 0; i < cs.size(); i++) { std::sort(r[i].begin(), r[i].end()); printf("%s, %2d tokens, weights in %s: median %6.1f G weights/s (%.1f GB/s), max %6.1f\n", cs[i].fmt ? "N4" : "P4", cs[i].M, nm[cs[i].set], r[i][4], r[i][4] / 2 * (cs[i].fmt ? SEGB / 8192. : 17. / 16), r[i][8]); }
}
