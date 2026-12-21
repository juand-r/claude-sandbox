// Which access pattern streams weights from DRAM fastest? 4 threads, 256 MB each, 2 MB pages, sum of all lines.
// streams: how many equally spaced positions are read in turn, 1088 bytes each. hint 0: none, 1: prefetcht0, 2: prefetcht1, 3: prefetcht2, 4: prefetchnta
#include <chrono>
#include <cstdio>
#include "../src/kern.h"
int PREFETCH = 0, PREFETCH2 = 0;
int main() {
    const size_t N = 256ull << 20; const int T = 4; uint8_t* b = huge<uint8_t>(N * T); Team tm(T); tm.run([&](int t) { memset(b + t * N, t + 1, N); });
    struct C { int streams, hint, dist; }; std::vector<C> cs; for (int s : {1, 2, 4}) for (C c : {C{s, 0, 0}, C{s, 1, 4352}, C{s, 1, 17408}, C{s, 2, 8704}, C{s, 2, 17408}, C{s, 2, 34816}, C{s, 2, 69632}, C{s, 3, 34816}, C{s, 4, 8704}}) cs.push_back(c);
    std::vector<std::vector<double>> r(cs.size()); static long sink[64][8];
    for (int rep = 0; rep < 7; rep++) for (size_t i = 0; i < cs.size(); i++) { const C c = cs[i]; const size_t part = N / 4 / c.streams / 1088 * 1088; const size_t off = (rep % 4) * (N / 4);
        auto t0 = std::chrono::steady_clock::now();
        tm.run([&](int t) { __m512i a = _mm512_setzero_si512(); const uint8_t* p = b + t * N + off;
            for (size_t k = 0; k < part; k += 1088) for (int s = 0; s < c.streams; s++) { const uint8_t* q = p + s * part + k;
                if (c.hint == 1) for (int l = 0; l < 1088; l += 64) _mm_prefetch(q + c.dist + l, _MM_HINT_T0);
                if (c.hint == 2) for (int l = 0; l < 1088; l += 64) _mm_prefetch(q + c.dist + l, _MM_HINT_T1);
                if (c.hint == 3) for (int l = 0; l < 1088; l += 64) _mm_prefetch(q + c.dist + l, _MM_HINT_T2);
                if (c.hint == 4) for (int l = 0; l < 1088; l += 64) _mm_prefetch(q + c.dist + l, _MM_HINT_NTA);
                for (int l = 0; l < 1088; l += 64) a = _mm512_add_epi64(a, _mm512_load_si512(q + l)); }
            sink[t][0] += _mm512_reduce_add_epi64(a); });
        r[i].push_back(part * c.streams * T / std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() / 1e9); }
    const char* h[] = {"none", "t0", "t1", "t2", "nta"};
    for (size_t i = 0; i < cs.size(); i++) { std::sort(r[i].begin(), r[i].end()); printf("%d stream%s prefetch %-4s %6d ahead: median %5.1f GB/s, max %5.1f\n", cs[i].streams, cs[i].streams > 1 ? "s" : " ", h[cs[i].hint], cs[i].dist, r[i][3], r[i][6]); }
}
