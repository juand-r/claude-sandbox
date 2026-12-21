// Kernel tests against straightforward float code: P4 pack + AMX multiply, attention with masks. Also kernel speed.
#include <chrono>
#include <random>
#include "kern.h"
int PREFETCH = 2176; long LEAD = 0; float FEED_RATE = 0;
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
            gemm_panel(m.panel(p), K / 64, a, M, Y, m.panel(0), true);
            for (int i = 0; i < M; i++) { for (int n = 0; n < 32; n++) y[n] = ((float*)&Y[i / 16 * 32 + n])[i % 16] * m.rs[p * 32 + n]; for (int n = 0; n < 32; n++) {
                double t = 0, e = 0; for (int k = 0; k < K; k++) t += (double)rows[p * 32 + n].d[k / 32] * rows[p * 32 + n].q[k] * X[i * K + k], e += (double)W[(p * 32 + n) * K + k] * X[i * K + k];
                err += (t - y[n]) * (t - y[n]); ref += t * t; q4 += (t - e) * (t - e); } }
        }
        printf("gemm input-scale spread %.1f K=%d M=%2d: relative rms error of the kernel %.4f, of 4-bit rounding itself %.4f\n", spread, K, M, sqrt(err / ref), sqrt(q4 / ref));
        if (spread < 2 && err > 0.1 * q4) die("gemm error too large");
    }
    {   // attention
        KV kv; kv.init(256); const int hi = 150, lo = 37; std::vector<float> k(128), v(128); std::vector<std::vector<float>> Ks, Vs;
        for (int s = 0; s < hi; s++) { for (auto& x : k) x = nd(g); for (auto& x : v) x = nd(g); kv.put(2, s, k.data(), v.data()); Ks.push_back(k); Vs.push_back(v); }
        std::vector<f16> q(8 * 128); for (auto& x : q) x = (f16)(nd(g) * .15f); std::vector<float> o(5 * 128); float* op[8]; for (int r = 0; r < 5; r++) op[r] = &o[r * 128];
        attend8(kv, 2, q.data(), 5, lo, hi, [&](int r, f16* s, int s0, int L) { for (int i = 0; i < L; i++) if (s0 + i < lo || s0 + i >= hi - r) s[i] = -INFINITY; }, op);
        double err = 0, ref = 0;
        for (int r = 0; r < 5; r++) { std::vector<double> p; double z = 0; for (int s = lo; s < hi - r; s++) { double t = 0; for (int d = 0; d < 128; d++) t += (double)q[r * 128 + d] * Ks[s][d]; p.push_back(exp(t)); z += p.back(); }
            for (int d = 0; d < 128; d++) { double t = 0; for (int s = lo; s < hi - r; s++) t += p[s - lo] / z * Vs[s][d]; err += (t - o[r * 128 + d]) * (t - o[r * 128 + d]); ref += t * t; } }
        printf("attention: relative rms error %.5f\n", sqrt(err / ref)); if (sqrt(err / ref) > 0.01) die("attention error too large");
    }
    // speed, weights in L2
    const int K = 2048, N = 1024; Mat m = pack(N, K, [&](int, Q4Row& r) { r.d.assign(K / 32, .01f); r.q.assign(K, 3); return true; }); Act a(K); for (auto& s : a.s) s[0] = s[1] = _mm512_set1_ps(1);
    for (int M : {1, 8, 16, 24, 32}) { __m512 Y[64]; double best = 1e9; for (int rep = 0; rep < 200; rep++) { auto t0 = std::chrono::steady_clock::now();
            for (int p = 0; p < m.panels(); p++) gemm_panel(m.panel(p), K / 64, a, M, Y, m.panel(0), true);
            best = std::min(best, std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count()); }
        printf("M=%2d: %.1f GB/s of weights per thread, %.0f GMAC/s\n", M, m.panels() * m.panel_bytes() / best / 1e9, (double)N * K * M / best / 1e9); }
}
