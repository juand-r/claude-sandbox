// Cycle cost of the pieces of one kernel step (64 inputs x 32 outputs, 16 token rows): expansion v1, expansion v2, tile work, both.
#include <chrono>
#include "../src/kern.h"
int PREFETCH = 0, PREFETCH2 = 0; std::vector<float>* CALIB = nullptr;
alignas(64) static int8_t LUT[256][16];
static double ghz() { auto t0 = std::chrono::steady_clock::now(); uint64_t x = 1; for (long i = 0; i < 20000000; i++) asm volatile("add $1, %0" : "+r"(x)); return 20000000 / std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() / 1e9; }
static inline __attribute__((always_inline)) void unpack2(const uint8_t* p, int8_t* B) {
    const __m512i lo = _mm512_set1_epi8(15);
#pragma GCC unroll 16
    for (int n = 0; n < 16; n++) { const uint8_t* s = p + 4 * n; const __m512i z = _mm512_load_si512(p + 64 + 64 * n);
        auto T = [&](unsigned a, unsigned b) { return _mm512_mask_broadcast_i32x4(_mm512_broadcast_i32x4(_mm_load_si128((__m128i*)LUT[a])), 0xFF00, _mm_load_si128((__m128i*)LUT[b])); };
        _mm512_store_si512(B + 128 * n, _mm512_shuffle_epi8(T(s[0], s[1]), _mm512_and_si512(z, lo)));
        _mm512_store_si512(B + 128 * n + 64, _mm512_shuffle_epi8(T(s[2], s[3]), _mm512_and_si512(_mm512_srli_epi16(z, 4), lo))); }
}
template <class F> static void t(const char* n, F f) { double best = 1e18, sum = 0; const int S = 512, R = 60; for (int r = 0; r < R; r++) { auto a = std::chrono::steady_clock::now(); for (int s = 0; s < S; s++) f(s); double x = std::chrono::duration<double>(std::chrono::steady_clock::now() - a).count() / S * 1e9; best = std::min(best, x); sum += x; }
    printf("  %-44s best %6.1f ns, mean %6.1f ns, best %4.0f cycles\n", n, best, sum / R, best * ghz()); }
int main() {
    setvbuf(stdout, nullptr, _IOLBF, 0);
    if (syscall(SYS_arch_prctl, 0x1023, 18)) return 1; Team::pin(1);
    uint8_t* w = huge<uint8_t>(512 * STEP); for (int i = 0; i < 512 * STEP; i++) w[i] = i * 7; for (int b = 0; b < 256; b++) for (int q = 0; q < 16; q++) LUT[b][q] = q;
    int8_t* ring = huge<int8_t>(8192); int8_t* X = huge<int8_t>(32 * 1024); alignas(64) int32_t C[1024]; const ScaleIdx ix = scale_idx(); tiles_for(32);
    for (int rep = 0; rep < 3; rep++) { printf("clock %.2f GHz\n", ghz());
        t("expansion v1", [&](int s) { unpack_step(w + (size_t)s * STEP, ring + (s & 3) * 2048, ix); });
        t("expansion v2", [&](int s) { unpack2(w + (size_t)s * STEP, ring + (s & 3) * 2048); });
        t("2 multiplies, tiles kept", [&](int s) { _tile_dpbssd(0, 4, 6); _tile_dpbssd(1, 5, 6); });
        t("2 multiplies, 3 tile loads", [&](int s) { _tile_loadd(4, ring, 64); _tile_loadd(5, ring + 1024, 64); _tile_loadd(6, X + (s & 31) * 1024, 64); _tile_dpbssd(0, 4, 6); _tile_dpbssd(1, 5, 6); });
        t("3 tile loads", [&](int s) { _tile_loadd(4, ring, 64); _tile_loadd(5, ring + 1024, 64); _tile_loadd(6, X + (s & 31) * 1024, 64); });
        t("v2 + multiplies, tiles loaded 2 steps later", [&](int s) { unpack2(w + (size_t)s * STEP, ring + (s & 3) * 2048); const int8_t* W = ring + ((s + 2) & 3) * 2048; _tile_loadd(4, W, 64); _tile_loadd(5, W + 1024, 64); _tile_loadd(6, X + (s & 31) * 1024, 64); _tile_dpbssd(0, 4, 6); _tile_dpbssd(1, 5, 6); });
        t("v1 + multiplies, tiles loaded 2 steps later", [&](int s) { unpack_step(w + (size_t)s * STEP, ring + (s & 3) * 2048, ix); const int8_t* W = ring + ((s + 2) & 3) * 2048; _tile_loadd(4, W, 64); _tile_loadd(5, W + 1024, 64); _tile_loadd(6, X + (s & 31) * 1024, 64); _tile_dpbssd(0, 4, 6); _tile_dpbssd(1, 5, 6); });
    }
}
