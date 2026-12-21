// Read-bandwidth vs working-set size, for 1..N pinned threads.
// Each thread reads its own private slice; reported size is the TOTAL over threads.
// Purpose: find how much of the advertised cache we really get in this VM.
#include <immintrin.h>
#include <pthread.h>
#include <sched.h>
#include <sys/mman.h>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <thread>
#include <vector>
using clk = std::chrono::steady_clock;

static void pin(int c) { cpu_set_t s; CPU_ZERO(&s); CPU_SET(c, &s); pthread_setaffinity_np(pthread_self(), sizeof s, &s); }

static __m512i read_pass(const char* p, size_t n) {
    __m512i a = _mm512_setzero_si512(), b = a, c = a, d = a;
    for (size_t i = 0; i + 256 <= n; i += 256) {
        a = _mm512_xor_si512(a, _mm512_load_si512(p + i));
        b = _mm512_xor_si512(b, _mm512_load_si512(p + i + 64));
        c = _mm512_xor_si512(c, _mm512_load_si512(p + i + 128));
        d = _mm512_xor_si512(d, _mm512_load_si512(p + i + 192));
    }
    return _mm512_xor_si512(_mm512_xor_si512(a, b), _mm512_xor_si512(c, d));
}

int main() {
    const size_t MAX = 2048ull << 20;
    char* buf = (char*)mmap(nullptr, MAX + (2 << 20), PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    buf = (char*)(((uintptr_t)buf + (2 << 20) - 1) & ~(uintptr_t)((2 << 20) - 1));
    madvise(buf, MAX, MADV_HUGEPAGE);
    memset(buf, 1, MAX);
    printf("total_KB threads GB/s\n");
    for (int T : {1, 2, 4}) {
        for (size_t kb : {32, 128, 512, 1024, 1536, 4096, 6144, 16384, 32768, 65536, 98304, 131072, 196608, 262144, 393216, 524288, 1048576, 2097152}) {
            size_t total = kb << 10, per = total / T / 4096 * 4096;
            if (per < 4096) continue;
            std::atomic<int> ready{0}; std::atomic<bool> go{false};
            std::vector<double> secs(T); size_t reps = std::max<size_t>(2, (size_t)(3e9 / per));
            std::vector<std::thread> th;
            for (int t = 0; t < T; t++) th.emplace_back([&, t] {
                pin(t); const char* p = buf + per * t;
                __m512i s = read_pass(p, per); s = _mm512_xor_si512(s, read_pass(p, per));
                ready++; while (!go) _mm_pause();
                auto t0 = clk::now();
                for (size_t r = 0; r < reps; r++) s = _mm512_xor_si512(s, read_pass(p, per));
                secs[t] = std::chrono::duration<double>(clk::now() - t0).count();
                volatile long long sink = _mm512_reduce_add_epi64(s); (void)sink;
            });
            while (ready < T) _mm_pause();
            go = true; for (auto& x : th) x.join();
            double gb = 0; for (int t = 0; t < T; t++) gb += per * reps / secs[t] / 1e9;
            printf("%8zu %d %8.1f\n", kb, T, gb); fflush(stdout);
        }
    }
}
