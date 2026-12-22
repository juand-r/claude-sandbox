// Which virtual CPUs share a physical core? Speed of the N4 kernel (weights in L2) on each CPU alone, on every pair, and on all four,
// each for 40 ms, again and again. Printed: speed relative to the median of that CPU alone; one line per round.
#include <chrono>
#include "../src/kern.h"
int PREFETCH = 0, PREFETCH2 = 0;
using C = std::chrono::steady_clock;
int main(int argc, char** argv) {
    const int T = 4, K = 1024, steps = K / 64, rounds = argc > 1 ? atoi(argv[1]) : 40; const size_t pb = (size_t)steps / SEG * N4SEG;
    uint8_t* w = huge<uint8_t>(pb * 48 * T); Team tm(T); std::vector<Act*> a; for (int i = 0; i < T; i++) { a.push_back(new Act(K)); for (auto& s : a[i]->s) s[0] = s[1] = _mm512_set1_ps(1); }
    tm.run([&](int t) { memset(w + pb * 48 * t, 0x37, pb * 48); });
    const int sets[] = {1, 2, 4, 8, 3, 5, 9, 6, 10, 12, 15}; const int N = 11; std::vector<std::array<std::array<double, 4>, 11>> r(rounds);
    for (auto& round : r) for (int s = 0; s < N; s++) tm.run([&](int t) { round[s][t] = 0; if (!(sets[s] >> t & 1)) return; __m512 Y[64]; const uint8_t* b = w + pb * 48 * t; auto t0 = C::now(); double n = 0, dt;
        do { for (int p = 0; p < 48; p++) gemm_panel_n4(b + p * pb, steps, *a[t], 16, Y, b + (p + 1) % 48 * pb); n += 48 * pb; dt = std::chrono::duration<double>(C::now() - t0).count(); } while (dt < .04); round[s][t] = n / dt / 1e9; });
    double base[4]; for (int t = 0; t < 4; t++) { std::vector<double> v; for (auto& x : r) v.push_back(x[t][t]); std::sort(v.begin(), v.end()); base[t] = v[v.size() / 2]; }
    printf("alone (GB/s, median): %.1f %.1f %.1f %.1f\n%9s", base[0], base[1], base[2], base[3], ""); for (int s = 0; s < N; s++) { char n[8] = {}; int k = 0; for (int t = 0; t < 4; t++) if (sets[s] >> t & 1) n[k++] = '0' + t; printf("%*s ", 5 * k, n); } printf("\n");
    for (size_t i = 0; i < r.size(); i++) { printf("%7.2f s", i * .44); for (int s = 0; s < N; s++) { for (int t = 0; t < 4; t++) if (sets[s] >> t & 1) printf(" %.2f", r[i][s][t] / base[t]); printf(" "); } printf("\n"); }
}
