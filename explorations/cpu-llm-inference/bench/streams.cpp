// How should a core read weights from memory? Each thread reads its own region with n sequential streams (n places far apart, advanced in turn),
// optionally with software prefetch ahead. All variants interleaved, medians of 9 rounds.
#include <chrono>
#include "../src/kern.h"
int PREFETCH = 0, PREFETCH2 = 0;
using C = std::chrono::steady_clock;
int main() {
    const int T = 4; const size_t reg = 320u << 20; uint8_t* buf = huge<uint8_t>(reg * T); Team tm(T); tm.run([&](int t) { memset(buf + reg * t, 1, reg); });
    struct V { int streams, chunk, pf, hint; }; std::vector<V> v; for (int s : {1, 2, 4, 8, 16}) for (int ch : {64, 256, 1024, 4096}) if (s > 1 || ch == 256) v.push_back({s, ch, 0, 0});
    for (int s : {1, 4}) for (int pf : {512, 1024, 2048, 4096}) for (int h : {0, 1}) v.push_back({s, 256, pf, h});
    std::vector<std::vector<double>> r(v.size()); size_t at = 0; const size_t n = 40u << 20;
    for (int rep = 0; rep < 9; rep++) for (size_t i = 0; i < v.size(); i++) { const V x = v[i]; at = (at + n + 4096 * 5) % (reg - 2 * n) / 4096 * 4096; const size_t len = n / x.streams / 4096 * 4096;
        auto t0 = C::now(); tm.run([&](int t) { const uint8_t* b = buf + reg * t + at; __m512i s = _mm512_setzero_si512();
            for (size_t o = 0; o < len; o += x.chunk) for (int k = 0; k < x.streams; k++) { const uint8_t* p = b + k * len + o; for (int j = 0; j < x.chunk; j += 64) { if (x.pf) { if (x.hint) _mm_prefetch(p + j + x.pf, _MM_HINT_T1); else _mm_prefetch(p + j + x.pf, _MM_HINT_T0); } s = _mm512_xor_si512(s, _mm512_load_si512(p + j)); } }
            asm volatile("" :: "v"(s)); });
        r[i].push_back((double)len * x.streams * T / std::chrono::duration<double>(C::now() - t0).count() / 1e9); }
    for (size_t i = 0; i < v.size(); i++) { std::sort(r[i].begin(), r[i].end()); printf("%2d streams, %4d bytes in turn, prefetch %4d %s: median %5.1f, best %5.1f GB/s\n", v[i].streams, v[i].chunk, v[i].pf, v[i].pf ? v[i].hint ? "T1" : "T0" : "  ", r[i][4], r[i][8]); }
}
