// How fast does the N4 kernel run when its weights come from L2, the shared L3 (SET MB in total) or DRAM, for several ways of reading ahead?
// usage: n4_stream [SET MB = 220]
#include <chrono>
#include "../src/kern.h"
int PREFETCH = 0, PREFETCH2 = 0;
using C = std::chrono::steady_clock;
int main(int argc, char** argv) {
    const int K = 1024, T = 4, steps = K / 64; const size_t pb = (size_t)steps / SEG * N4SEG, set = (argc > 1 ? atoi(argv[1]) : 220) * 1000000ull / T / pb, all = 1200000000ull / T / pb;
    uint8_t* big = huge<uint8_t>(pb * all * T); Team tm(T); std::vector<Act*> a; for (int i = 0; i < T; i++) { a.push_back(new Act(K)); for (auto& s : a[i]->s) s[0] = s[1] = _mm512_set1_ps(1); } tm.run([&](int t) { memset(big + pb * all * t, 0x37, pb * all); });
    struct V { const char* name; int where, p1, p2, mode; }; std::vector<V> v;
    for (int w : {0, 1, 2}) { v.push_back({"reading only", w, 0, 0, 1}); v.push_back({"hardware only", w, 0, 0, 0}); if (w) { for (int p2 : {4096, 8192, 16384, 32768}) v.push_back({"to L2", w, 0, p2, 0}); for (int p1 : {1024, 2048, 4096}) v.push_back({"to L1", w, p1, 0, 0}); for (int p1 : {2048, 4096}) for (int p2 : {16384, 32768}) v.push_back({"both", w, p1, p2, 0}); v.push_back({"read next panel, then multiply", w, 0, 0, 2}); } }
    std::vector<std::vector<double>> r(v.size());
    for (int rep = 0; rep < 7; rep++) for (size_t i = 0; i < v.size(); i++) { const V x = v[i]; PREFETCH = x.p1; PREFETCH2 = x.p2; const size_t n = x.where == 0 ? 48 : x.where == 1 ? set : 2500, off = x.where == 2 ? set + (rep * v.size() + i) * 2500 % (all - set - 2500) : 0; const int R = x.where == 0 ? 60 : 1;
        auto go = [&](int t, int R) { __m512 Y[64]; const uint8_t* b = big + pb * (all * t + off); auto read = [](const uint8_t* p, size_t n) { __m512i s = _mm512_setzero_si512(); for (const uint8_t* e = p + n; p < e; p += 256) { for (int j = 0; j < 4; j++) s = _mm512_xor_si512(s, _mm512_load_si512(p + 64 * j)); } asm volatile("" :: "v"(s)); };
            for (int z = 0; z < R; z++) for (size_t p = 0; p < n; p++) { const uint8_t *w = b + p * pb, *f = b + (p + 1) % n * pb; if (x.mode) read(w, pb); if (x.mode != 1) gemm_panel_n4(w, steps, *a[t], 16, Y, f); } };
        if (x.where < 2) tm.run([&](int t) { go(t, 1); }); auto t0 = C::now(); tm.run([&](int t) { go(t, R); }); r[i].push_back((double)R * n * T * pb / std::chrono::duration<double>(C::now() - t0).count() / 1e9); }
    const char* nm[] = {"L2", "L3 set", "DRAM"}; for (size_t i = 0; i < v.size(); i++) { std::sort(r[i].begin(), r[i].end()); printf("%-7s %-31s L1 %5d, L2 %6d bytes ahead: median %6.1f GB/s, max %6.1f\n", nm[v[i].where], v[i].name, v[i].p1, v[i].p2, r[i][3], r[i][6]); }
}
