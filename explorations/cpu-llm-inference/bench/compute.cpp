// Peak int8 multiply-accumulate throughput, AMX tiles vs AVX512-VNNI, for 1..4 pinned threads.
// Data stays in L1/L2 so this measures compute only. If 4 threads give ~2x of 1 thread,
// the vCPUs are hyperthread pairs sharing execution units.
#include <immintrin.h>
#include <pthread.h>
#include <sched.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <thread>
#include <vector>
using clk = std::chrono::steady_clock;
static void pin(int c) { cpu_set_t s; CPU_ZERO(&s); CPU_SET(c, &s); pthread_setaffinity_np(pthread_self(), sizeof s, &s); }
struct alignas(64) TileCfg { uint8_t palette = 1, start = 0, rsv[14] = {}; uint16_t colsb[16] = {}; uint8_t rows[16] = {}; };

// returns GMAC/s
static double amx(double secs) {
    TileCfg c; for (int i = 0; i < 8; i++) { c.colsb[i] = 64; c.rows[i] = 16; }
    _tile_loadconfig(&c);
    alignas(64) static thread_local int8_t w[8][1024], x[2][1024]; alignas(64) int32_t out[256];
    long n = 0; auto t0 = clk::now(); double el;
    do {
        _tile_zero(0); _tile_zero(1); _tile_zero(2); _tile_zero(3);
        for (int r = 0; r < 256; r++) {
            _tile_loadd(4, x[0], 64); _tile_loadd(6, w[r & 3], 64); _tile_dpbusd(0, 4, 6);
            _tile_loadd(7, w[4 + (r & 3)], 64); _tile_dpbusd(1, 4, 7);
            _tile_loadd(5, x[1], 64); _tile_dpbusd(2, 5, 6); _tile_dpbusd(3, 5, 7);
        }
        _tile_stored(0, out, 64); _tile_stored(1, out, 64); _tile_stored(2, out, 64); _tile_stored(3, out, 64);
        n += 256L * 4 * 16 * 16 * 64;
        el = std::chrono::duration<double>(clk::now() - t0).count();
    } while (el < secs);
    _tile_release();
    return n / el / 1e9;
}
static double vnni(double secs) {
    // Accumulators are explicit registers: an array of 24 zmm in a loop gets spilled to the
    // stack by gcc and then measures store-forwarding latency instead of VNNI throughput.
    alignas(64) static thread_local int8_t wt[16][64]; const int8_t (*w)[64] = wt;
    __m512i a0, a1, a2, a3, a4, a5, a6, a7, a8, a9, a10, a11, x = _mm512_set1_epi8(3);
    a0 = a1 = a2 = a3 = a4 = a5 = a6 = a7 = a8 = a9 = a10 = a11 = _mm512_setzero_si512();
    long n = 0; auto t0 = clk::now(); double el;
    do {
        for (int r = 0; r < 8192; r++) {
#define S(i) a##i = _mm512_dpbusd_epi32(a##i, x, _mm512_load_si512(w[i]));
            S(0) S(1) S(2) S(3) S(4) S(5) S(6) S(7) S(8) S(9) S(10) S(11)
#undef S
            asm volatile("" ::: "memory");
        }
        n += 8192L * 12 * 64; el = std::chrono::duration<double>(clk::now() - t0).count();
    } while (el < secs);
    __m512i s = _mm512_setzero_si512();
#define S(i) s = _mm512_add_epi32(s, a##i);
    S(0) S(1) S(2) S(3) S(4) S(5) S(6) S(7) S(8) S(9) S(10) S(11)
#undef S
    volatile int sink = _mm512_reduce_add_epi32(s); (void)sink;
    return n / el / 1e9;
}
int main() {
    if (syscall(SYS_arch_prctl, 0x1023, 18)) { perror("AMX permission"); return 1; }
    for (int rep = 0; rep < 3; rep++) for (int k = 0; k < 2; k++) for (int T : {1, 2, 3, 4}) {
        std::vector<double> r(T); std::vector<std::thread> th; std::atomic<int> rd{0};
        for (int t = 0; t < T; t++) th.emplace_back([&, t] { pin(t); rd++; while (rd < T) _mm_pause(); r[t] = k ? vnni(.5) : amx(.5); });
        for (auto& x : th) x.join();
        double s = 0; for (double v : r) s += v;
        printf("%s threads=%d  %5.0f GMAC/s total  per thread:", k ? "VNNI" : "AMX ", T, s);
        for (double v : r) printf(" %.0f", v); puts("");
    }
}
