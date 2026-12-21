// Can weights arrive in the background? Each of 4 threads repeats on fresh DRAM: issue prefetches for a block, do something for a while, read the block.
#include <chrono>
#include <cstdio>
#include "../src/kern.h"
int PREFETCH = 0; long LEAD = 0; float FEED_RATE = 0;
static double us(uint64_t c) { static double g = [] { auto a = std::chrono::steady_clock::now(); uint64_t x = __rdtsc(); while (std::chrono::steady_clock::now() - a < std::chrono::milliseconds(50)); return (__rdtsc() - x) / 50000.0; }(); return c / g; }
int main() {
    us(1); const size_t N = 512ull << 20; const int T = 4; uint8_t* b = huge<uint8_t>(N * T); Team tm(T); tm.run([&](int t) { memset(b + t * N, 1, N); });
    printf("block, hint: microseconds to issue all prefetches back to back | then, after 30 us idle, to read the block (GB/s per thread)\n");
    for (int kb : {32, 128, 512}) for (int h = 0; h < 4; h++) { std::vector<double> is[64], rd[64];
        tm.run([&](int t) { const size_t B = kb << 10; size_t at = (size_t)h * (N / 4); __m512i s = _mm512_setzero_si512();
            for (int rep = 0; rep < 60; rep++, at += B) { const uint8_t* p = b + t * N + at; uint64_t c0 = __rdtsc();
                for (size_t l = 0; l < B; l += 64) { if (h == 1) _mm_prefetch(p + l, _MM_HINT_T0); if (h == 2) _mm_prefetch(p + l, _MM_HINT_T1); if (h == 3) _mm_prefetch(p + l, _MM_HINT_T2); }
                uint64_t c1 = __rdtsc(); while (us(__rdtsc() - c1) < 30) _mm_pause(); uint64_t c2 = __rdtsc(); for (size_t l = 0; l < B; l += 64) s = _mm512_add_epi64(s, _mm512_load_si512(p + l)); asm volatile("" :: "v"(s)); uint64_t c3 = __rdtsc();
                is[t].push_back(us(c1 - c0)); rd[t].push_back(us(c3 - c2)); } });
        std::vector<double> a, c; for (int t = 0; t < T; t++) a.insert(a.end(), is[t].begin(), is[t].end()), c.insert(c.end(), rd[t].begin(), rd[t].end()); std::sort(a.begin(), a.end()); std::sort(c.begin(), c.end());
        const char* nm[] = {"none", "t0", "t1", "t2"}; const double A = a[a.size() / 2], C = c[c.size() / 2]; printf("%4d KB %-4s: %7.2f | %7.2f (%.1f)\n", kb, nm[h], A, C, kb * 1.024 / C); }
    // compute while prefetching: a fixed amount of register-only work, or work on 256 KB in L2, with and without a trickle of prefetches
    for (int work = 0; work < 2; work++) for (int lines : {0, 1, 2, 4, 8}) for (int h : {2, 3}) { std::vector<double> tm_[64], rd[64];
        tm.run([&](int t) { float* w = huge<float>(65536); size_t at = (size_t)(work * 2 + h % 2) * (N / 4) + (lines * 12ull << 20); __m512 s = _mm512_set1_ps(1);
            for (int rep = 0; rep < 40; rep++) { for (int i = 0; i < 65536; i += 16) s = _mm512_add_ps(s, _mm512_load_ps(w + i)); const uint8_t* p = b + t * N + at; const int IT = 1024; at += IT * lines * 64; uint64_t c0 = __rdtsc();
                for (int i = 0; i < IT; i++) { if (h == 2) for (int l = 0; l < lines; l++) _mm_prefetch(p + (i * lines + l) * 64, _MM_HINT_T1); else for (int l = 0; l < lines; l++) _mm_prefetch(p + (i * lines + l) * 64, _MM_HINT_T2);
                    if (work) for (int l = 0; l < 4; l++) { __m512 x = _mm512_load_ps(w + (i * 4 + l) * 16); for (int z = 0; z < 6; z++) x = _mm512_fmadd_ps(x, s, x); _mm512_store_ps(w + (i * 4 + l) * 16, x); }
                    else for (int z = 0; z < 15; z++) s = _mm512_fmadd_ps(s, s, s); }
                asm volatile("" :: "v"(s)); uint64_t c1 = __rdtsc(); __m512i q = _mm512_setzero_si512(); for (int l = 0; l < IT * lines; l++) q = _mm512_add_epi64(q, _mm512_load_si512(p + l * 64)); asm volatile("" :: "v"(q)); uint64_t c2 = __rdtsc(); tm_[t].push_back(us(c1 - c0)); rd[t].push_back(us(c2 - c1)); } });
        std::vector<double> a, c; for (int t = 0; t < T; t++) a.insert(a.end(), tm_[t].begin(), tm_[t].end()), c.insert(c.end(), rd[t].begin(), rd[t].end()); std::sort(a.begin(), a.end()); std::sort(c.begin(), c.end());
        printf("%s work + %d lines per item (%s): work %.1f us, reading them afterwards %.1f us (%.1f GB/s if from DRAM alone it would be ~16)\n", work ? "L2 " : "FMA", lines, h == 2 ? "t1" : "t2", a[a.size() / 2], c[c.size() / 2], lines * 65.536 / std::max(c[c.size() / 2], .01)); }
}
