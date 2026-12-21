// Can a "resident" set stay in L3 while a much larger set is streamed from DRAM between uses?
// Each cycle: read RES MB (the drafter), then stream 800 MB (the target). We time both parts.
// Policies for the big stream: plain loads; prefetchnta ahead; prefetcht1 ahead.
#include <immintrin.h>
#include <pthread.h>
#include <sys/mman.h>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <thread>
#include <vector>
using clk = std::chrono::steady_clock;
static void pin(int c) { cpu_set_t s; CPU_ZERO(&s); CPU_SET(c, &s); pthread_setaffinity_np(pthread_self(), sizeof s, &s); }
static char* big(size_t n) {
    char* b = (char*)mmap(nullptr, n + (2 << 20), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    b = (char*)(((uintptr_t)b + (2 << 20) - 1) & ~(uintptr_t)((2 << 20) - 1)); madvise(b, n, MADV_HUGEPAGE); memset(b, 1, n); return b;
}
template <int POL, int DIST> static __m512i rd(const char* p, size_t n) {
    __m512i a = _mm512_setzero_si512(), b = a, c = a, d = a;
    for (size_t i = 0; i < n; i += 256) {
        if (POL == 1) for (int j = 0; j < 4; j++) _mm_prefetch(p + i + DIST + 64 * j, _MM_HINT_NTA);
        if (POL == 2) for (int j = 0; j < 4; j++) _mm_prefetch(p + i + DIST + 64 * j, _MM_HINT_T1);
        a = _mm512_xor_si512(a, _mm512_load_si512(p + i));       b = _mm512_xor_si512(b, _mm512_load_si512(p + i + 64));
        c = _mm512_xor_si512(c, _mm512_load_si512(p + i + 128)); d = _mm512_xor_si512(d, _mm512_load_si512(p + i + 192));
    }
    return _mm512_xor_si512(_mm512_xor_si512(a, b), _mm512_xor_si512(c, d));
}
int main() {
    const int T = 4; const size_t S = 800ull << 20, RMAX = 256ull << 20;
    char *stream = big(S), *res = big(RMAX);
    auto run = [&](const char* name, size_t R, auto fn) {
        std::atomic<int> cnt{0}; std::atomic<int> epoch{0}; double tr = 0, ts = 0; const int C = 12;
        auto bar = [&] { int e = epoch; if (++cnt == T) { cnt = 0; epoch = e + 1; } else while (epoch == e) _mm_pause(); };
        std::vector<std::thread> th;
        for (int t = 0; t < T; t++) th.emplace_back([&, t] {
            pin(t); __m512i s = _mm512_setzero_si512();
            for (int c = 0; c < C; c++) {
                bar(); auto t0 = clk::now(); s = _mm512_xor_si512(s, rd<0, 0>(res + R / T * t, R / T));
                bar(); auto t1 = clk::now(); s = _mm512_xor_si512(s, fn(stream + S / T * t, S / T));
                bar(); auto t2 = clk::now();
                if (!t && c > 1) tr += std::chrono::duration<double>(t1 - t0).count(), ts += std::chrono::duration<double>(t2 - t1).count();
            }
            volatile long long k = _mm512_reduce_add_epi64(s); (void)k;
        });
        for (auto& x : th) x.join();
        printf("%-10s resident %3zu MB: resident read %6.1f GB/s, stream %5.1f GB/s\n", name, R >> 20, R * (C - 2.) / tr / 1e9, S * (C - 2.) / ts / 1e9); fflush(stdout);
    };
    for (size_t mb : {32, 96, 160, 208}) {
        run("plain", mb << 20, rd<0, 0>); run("nta+1K", mb << 20, rd<1, 1024>); run("nta+4K", mb << 20, rd<1, 4096>);
        run("t1+4K", mb << 20, rd<2, 4096>);
    }
}
