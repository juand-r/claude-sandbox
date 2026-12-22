// Does the machine slow down under sustained load? Every 100 ms: speed of a scalar dependency chain (clock frequency), of the N4 kernel from L2,
// and of the cores' stolen time, starting after an idle pause.
// usage: throttle SECONDS MODE(0 scalar, 1 kernel from L2, 2 plain reads from DRAM) IDLE_SECONDS
#include <chrono>
#include <unistd.h>
#include "../src/kern.h"
int PREFETCH = 0, PREFETCH2 = 0;
using C = std::chrono::steady_clock;
static long steal() { FILE* f = fopen("/proc/stat", "r"); long v[8]; fscanf(f, "cpu %ld %ld %ld %ld %ld %ld %ld %ld", v, v + 1, v + 2, v + 3, v + 4, v + 5, v + 6, v + 7); fclose(f); return v[7]; }
int main(int argc, char** argv) {
    const double secs = atof(argv[1]); const int mode = atoi(argv[2]), T = 4, K = 1024, steps = K / 64; const size_t pb = (size_t)steps / SEG * N4SEG, big = 400000000;
    uint8_t* w = huge<uint8_t>(big * T); Team tm(T); std::vector<Act*> a; for (int i = 0; i < T; i++) { a.push_back(new Act(K)); for (auto& s : a[i]->s) s[0] = s[1] = _mm512_set1_ps(1); }
    tm.run([&](int t) { memset(w + big * t, 0x37, big); }); sleep(atoi(argv[3])); std::vector<size_t> pos(T); auto t0 = C::now(), last = t0; long st = steal(); double work = 0; int line = 0;
    while (true) {
        std::vector<double> d(T);
        tm.run([&](int t) { uint8_t* b = w + big * t; if (mode == 0) { uint64_t x = t; for (int i = 0; i < 2000000; i++) asm volatile("add $1, %0" : "+r"(x)); d[t] = 2e6; }
            else if (mode == 1) { __m512 Y[64]; for (int r = 0; r < 40; r++) for (int p = 0; p < 48; p++) gemm_panel_n4(b + p * pb, steps, *a[t], 16, Y, b + (p + 1) % 48 * pb); d[t] = 40. * 48 * pb; }
            else { __m512i s = _mm512_setzero_si512(); size_t n = 8000000 / 256 * 256; if (pos[t] + n > big) pos[t] = 0; for (size_t i = 0; i < n; i += 256) for (int j = 0; j < 4; j++) s = _mm512_xor_si512(s, _mm512_load_si512(b + pos[t] + i + 64 * j)); asm volatile("" :: "v"(s)); pos[t] += n; d[t] = n; } });
        for (double x : d) work += x; auto now = C::now(); double dt = std::chrono::duration<double>(now - last).count();
        if (dt >= .1) { long s = steal(); printf("%.1f%s", work / dt / 1e9, s - st > 1 ? "*" : ""); printf(++line % 20 ? " " : "\n"); st = s; work = 0; last = now; }
        if (std::chrono::duration<double>(now - t0).count() > secs) break;
    }
    printf("\n");
}
