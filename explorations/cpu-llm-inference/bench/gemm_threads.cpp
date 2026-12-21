// Compute ceiling of the P4 multiply: 1, 2 or 4 threads at once, each on its own weights held in L2 (1.1 MB) or streamed from DRAM.
#include <chrono>
#include "../src/kern.h"
int PREFETCH = 4352, PREFETCH2 = 17408; std::vector<float>* CALIB = nullptr;
int main() {
    const int K = 2048; Mat big = pack(4 * 8192, K, [&](int, Q4Row& r) { r.d.assign(K / 32, .01f); r.q.assign(K, 3); return true; });
    for (int rep = 0; rep < 2; rep++) for (int T : {1, 2, 4}) { Team tm(T); std::vector<Act*> a; for (int i = 0; i < T; i++) a.push_back(new Act(K));
        for (int panels : {32, 2048 / 8 * 1 }) for (int M : {1, 16, 32}) { double tot = 0; std::vector<double> s(T);
            const int R = panels == 32 ? 150 : 20;
            tm.run([&](int t) { alignas(64) int32_t C[MR * 32]; const int p0 = t * 256; const int rounds = R; tm.bar(); auto t0 = std::chrono::steady_clock::now();
                for (int r = 0; r < rounds; r++) for (int p = 0; p < panels; p++) { const int q = p0 + p; gemm_panel(big.panel(q), K / 64, a[t]->q, M, C, big.panel(p0 + (p + 1) % panels)); }
                s[t] = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); });
            for (double x : s) tot += R * panels * big.panel_bytes() / x / 1e9;
            printf("%d threads, %5.1f MB each, %2d rows: %5.1f GB/s total\n", T, panels * big.panel_bytes() / 1e6, M, tot); } for (auto x : a) munmap(x->q, 1), delete x; }
}
