// Kernel tests against straightforward float code: P4 pack + AMX multiply, attention with masks. Also kernel speed.
#include <chrono>
#include <random>
#include "kern.h"
int PREFETCH = 4352, PREFETCH2 = 17408;
int main() {
    if (syscall(SYS_arch_prctl, 0x1023, 18)) die("no AMX");
    std::mt19937 g(1); std::normal_distribution<float> nd;
    for (float spread : {0.f, 1.f, 2.f}) for (int K : {2048, 7680}) for (int M : {1, 17, 32}) {
        const int N = 64; std::vector<float> W(N * K), X(M * K), cs(K / 32);
        for (auto& x : cs) x = expf(spread * nd(g)); for (auto& x : W) x = nd(g) * (g() % 7 == 0 ? -.3f : 1.f); for (int i = 0; i < M * K; i++) X[i] = nd(g) * cs[i % K / 32];
        std::vector<Q4Row> rows(N); for (int n = 0; n < N; n++) q4_from_f32(&W[n * K], K, rows[n]);
        Mat m = pack(N, K, [&](int n, Q4Row& r) { r = rows[n]; return true; });
        Act a(K); alignas(64) float sc[MR], v[4][16];
        for (int sg = 0; sg * SEG * 64 < K; sg++) { const int k0 = sg * SEG * 64, k1 = std::min(K, k0 + SEG * 64);
            for (int i = 0; i < MR; i++) { float mx = 1e-9f; if (i < M) for (int k = k0; k < k1; k++) mx = std::max(mx, fabsf(X[i * K + k])); sc[i] = mx / 127; }
            for (int g = 0; g < 2; g++) { a.s[sg][g] = _mm512_load_ps(sc + 16 * g); for (int k = k0; k < k1; k += 4) { for (int j = 0; j < 4; j++) for (int r = 0; r < 16; r++) v[j][r] = 16 * g + r < M ? X[(16 * g + r) * K + k + j] / sc[16 * g + r] : 0;
                _mm512_store_si512(a.q + (size_t)(k / 64) * XS + g * 1024 + k % 64 / 4 * 64, quad(_mm512_load_ps(v[0]), _mm512_load_ps(v[1]), _mm512_load_ps(v[2]), _mm512_load_ps(v[3]))); } } }
        double err = 0, ref = 0, q4 = 0; __m512 Y[64]; float y[32];
        for (int p = 0; p < 2; p++) {
            gemm_panel(m.panel(p), K / 64, a, M, Y, m.panel(0));
            for (int i = 0; i < M; i++) { for (int n = 0; n < 32; n++) y[n] = ((float*)&Y[i / 16 * 32 + n])[i % 16] * m.rs[p * 32 + n]; for (int n = 0; n < 32; n++) {
                double t = 0, e = 0; for (int k = 0; k < K; k++) t += (double)rows[p * 32 + n].d[k / 32] * rows[p * 32 + n].q[k] * X[i * K + k], e += (double)W[(p * 32 + n) * K + k] * X[i * K + k];
                err += (t - y[n]) * (t - y[n]); ref += t * t; q4 += (t - e) * (t - e); } }
        }
        printf("gemm input-scale spread %.1f K=%d M=%2d: relative rms error of the kernel %.4f, of 4-bit rounding itself %.4f\n", spread, K, M, sqrt(err / ref), sqrt(q4 / ref));
        if (spread < 2 && err > 0.1 * q4) die("gemm error too large");
    }
    for (int K : {1024, 3072}) for (int M : {1, 16, 17, 32}) {   // N4 against sums over the codes: integers inside a segment, so only float rounding may differ
        const int N = 60, Z = K / 512; std::vector<uint8_t> c(N * K); std::vector<float> s(N * Z); for (auto& x : c) x = g() % 16; for (auto& x : s) x = nd(g);
        Mat m = pack_n4(N, K, [&](int n, uint8_t* q, float* d) { std::copy(&c[n * K], &c[n * K] + K, q); std::copy(&s[n * Z], &s[n * Z] + Z, d); return true; });
        Act a(K); std::vector<int> x(M * K); alignas(64) float as[SEGMAX][MR]; for (int z = 0; z < Z; z++) { for (float& v : as[z]) v = expf(nd(g)); for (int h = 0; h < 2; h++) a.s[z][h] = _mm512_load_ps(as[z] + 16 * h); }
        memset(a.q, 0, K / 64 * XS); for (int i = 0; i < M; i++) for (int k = 0; k < K; k++) a.q[(size_t)(k / 64) * XS + i / 16 * 1024 + k % 64 / 4 * 64 + i % 16 * 4 + k % 4] = x[i * K + k] = (int)(g() % 255) - 127;
        for (int k = 0; k < K / 64; k++) for (int h = 0; h < 2; h++) { alignas(64) int32_t t[16] = {}; for (int i = h * 16; i < std::min(M, h * 16 + 16); i++) for (int j = 0; j < 64; j++) t[i % 16] += 8 * x[i * K + k * 64 + j]; a.sum[k * 2 + h] = _mm512_load_si512(t); }
        double worst = 0; __m512 Y[64]; for (int p = 0; p < m.panels(); p++) { gemm_panel(m, p, a, M, Y, m.panel(0));
            for (int i = 0; i < M; i++) for (int n = 0; n < 32; n++) { double t = 0, size = 0; const int o = p * 32 + n; if (o < N) for (int z = 0; z < Z; z++) { long q = 0; for (int k = z * 512; k < z * 512 + 512; k++) q += (long)(c[o * K + k] - 8) * x[i * K + k]; const double e = (double)q * s[o * Z + z] * as[z][i]; t += e; size += fabs(e); }
                worst = std::max(worst, fabs(((float*)&Y[i / 16 * 32 + n])[i % 16] - t) / (size + 1e-9)); } }
        printf("N4 K=%d M=%2d: largest relative error %.1e\n", K, M, worst); if (worst > 1e-6) die("N4 kernel is wrong");
    }
    for (int R : {5, 32}) {   // attention: random keys, values and queries, a lower bound and a mask; tokens put 16 at a time at odd slots, some moved
        constexpr int D = 128; KV kv; kv.init(256); const int hi = 150, lo = 37; std::vector<std::vector<float>> Ks(hi + 1), Vs(hi + 1);
        for (int s = 0; s <= hi; s++) { const float f = expf(nd(g)); for (int d = 0; d < D; d++) Ks[s].push_back(nd(g)), Vs[s].push_back(nd(g) * f); }
        for (int s = 5; s < hi; s += 11) { const int n = std::min(11, hi - s); __m512 k[D], v[D]; alignas(64) float a[16] = {}, b[16] = {};
            for (int d = 0; d < D; d++) { for (int r = 0; r < n; r++) a[r] = Ks[s + r == 60 ? 61 : s + r][d], b[r] = Vs[s + r == 60 ? 61 : s + r][d]; k[d] = _mm512_load_ps(a); v[d] = _mm512_load_ps(b); } kv.put(2, s, n, k, v); }
        Ks[60] = Ks[61]; Vs[60] = Vs[61]; kv.move(2, 100, 64); Ks[64] = Ks[100]; Vs[64] = Vs[100];
        std::vector<float> qf(32 * D), o(32 * D), sq(32); std::vector<int8_t> q(32 * D); float* op[32];
        for (int r = 0; r < R; r++) { op[r] = &o[r * D]; float m = 0; for (int d = 0; d < D; d++) qf[r * D + d] = nd(g) * .2f, m = std::max(m, fabsf(qf[r * D + d])); sq[r] = m / 127; for (int d = 0; d < D; d++) q[r * D + d] = (int8_t)lrintf(qf[r * D + d] / sq[r]); }
        attend(kv, 2, q.data(), sq.data(), R, lo, hi, [&](int r, float* s, int s0, int L) { for (int i = 0; i < L; i++) if (s0 + i < lo || s0 + i >= hi - r) s[i] = -INFINITY; }, op);
        double err = 0, ref = 0;
        for (int r = 0; r < R; r++) { std::vector<double> p; double z = 0; for (int s = lo; s < hi - r; s++) { double t = 0; for (int d = 0; d < D; d++) t += (double)qf[r * D + d] * Ks[s][d]; p.push_back(exp(t)); z += p.back(); }
            for (int d = 0; d < D; d++) { double t = 0; for (int s = lo; s < hi - r; s++) t += p[s - lo] / z * Vs[s][d]; err += (t - o[r * D + d]) * (t - o[r * D + d]); ref += t * t; } }
        printf("attention, %d queries: relative rms error %.5f\n", R, sqrt(err / ref)); if (sqrt(err / ref) > 0.04) die("attention error too large");
    }
    // speed, weights in L2
    const int K = 2048, N = 1024; Mat m = pack(N, K, [&](int, Q4Row& r) { r.d.assign(K / 32, .01f); r.q.assign(K, 3); return true; }); Act a(K); for (auto& s : a.s) s[0] = s[1] = _mm512_set1_ps(1);
    for (int M : {1, 8, 16, 24, 32}) { __m512 Y[64]; double best = 1e9; for (int rep = 0; rep < 200; rep++) { auto t0 = std::chrono::steady_clock::now();
            for (int p = 0; p < m.panels(); p++) gemm_panel(m.panel(p), K / 64, a, M, Y, m.panel(0));
            best = std::min(best, std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count()); }
        printf("M=%2d: %.1f GB/s of weights per thread, %.0f GMAC/s\n", M, m.panels() * m.panel_bytes() / best / 1e9, (double)N * K * M / best / 1e9); }
}
