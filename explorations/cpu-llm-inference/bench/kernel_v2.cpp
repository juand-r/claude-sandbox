// Two ways to feed 4-bit weights to AMX, compared on 4 threads with weights in L2 or DRAM.
//  v1 (src/kern.h at commit "first working engine"): weights are the VNNI tile, block scales multiplied in with vpmulhrsw.
//  v2: weights are the row tile (one output per row, 64 inputs), expanded by vpshufb with a 16-entry table per block scale.
#include <chrono>
#include "../src/kern.h"
int PREFETCH = 4352, PREFETCH2 = 17408; std::vector<float>* CALIB = nullptr;
alignas(64) static int8_t LUT[256][16];
static thread_local bool cfg2 = false;
template <int G> static void gemm_v2(const uint8_t* w, int steps, const int8_t* X, int32_t* C, const uint8_t* following) {
    alignas(64) int8_t ring[4][2048]; const size_t end = (size_t)steps * STEP; const __m512i lo = _mm512_set1_epi8(15);
    _tile_zero(0); _tile_zero(1); if (G > 1) { _tile_zero(2); _tile_zero(3); }
    for (int k = 0; k < steps + 2; k++) {
        if (k < steps) {
            const uint8_t* p = w + (size_t)k * STEP; int8_t* B = ring[k & 3];
            size_t at = (size_t)k * STEP + PREFETCH; const uint8_t* pf = at < end ? w + at : following + (at - end); for (int l = 0; l < STEP; l += 64) _mm_prefetch(pf + l, _MM_HINT_T0);
            if (PREFETCH2) { at = (size_t)k * STEP + PREFETCH2; pf = at < end ? w + at : following + (at - end); for (int l = 0; l < STEP; l += 64) _mm_prefetch(pf + l, _MM_HINT_T1); }
#pragma GCC unroll 8
            for (int n = 0; n < 16; n++) { uint32_t s; memcpy(&s, p + 4 * n, 4); const __m512i z = _mm512_load_si512(p + 64 + 64 * n);
                auto T = [&](unsigned a, unsigned b) { return _mm512_mask_broadcast_i32x4(_mm512_broadcast_i32x4(_mm_load_si128((__m128i*)LUT[a])), 0xFF00, _mm_load_si128((__m128i*)LUT[b])); };
                _mm512_store_si512(B + 128 * n, _mm512_shuffle_epi8(T(s & 255, s >> 8 & 255), _mm512_and_si512(z, lo)));
                _mm512_store_si512(B + 128 * n + 64, _mm512_shuffle_epi8(T(s >> 16 & 255, s >> 24), _mm512_and_si512(_mm512_srli_epi16(z, 4), lo))); }
        }
        if (k >= 2) { const int j = k - 2; const int8_t *W = ring[j & 3], *A = X + (size_t)j * 1024 * G;
            _tile_loadd(4, W, 64); _tile_loadd(5, W + 1024, 64); _tile_loadd(6, A, 64); _tile_dpbssd(0, 4, 6); _tile_dpbssd(1, 5, 6);
            if (G > 1) { _tile_loadd(7, A + 1024, 64); _tile_dpbssd(2, 4, 7); _tile_dpbssd(3, 5, 7); } }
    }
    _tile_stored(0, C, 64); _tile_stored(1, C + 256, 64); if (G > 1) { _tile_stored(2, C + 512, 64); _tile_stored(3, C + 768, 64); }
}
int main() {
    for (int b = 0; b < 256; b++) for (int q = 0; q < 16; q++) LUT[b][q] = (int8_t)lrintf((q - 8) * (int8_t)b / 8.f);
    const int K = 2048, P = 1024; Mat big = pack(P * 32, K, [&](int, Q4Row& r) { r.d.assign(K / 32, .01f); r.q.assign(K, 3); return true; });
    Team tm(4); std::vector<Act*> a; for (int i = 0; i < 4; i++) a.push_back(new Act(K));
    for (int rep = 0; rep < 3; rep++) for (int panels : {32, 256}) for (int M : {16, 32}) for (int v : {1, 2}) {
        std::vector<double> s(4); const int R = panels == 32 ? 160 : 20;
        tm.run([&](int t) { alignas(64) int32_t C[MR * 32]; tiles_for(32); const int p0 = t * 256; tm.bar(); auto t0 = std::chrono::steady_clock::now();
            for (int r = 0; r < R; r++) for (int p = 0; p < panels; p++) { const uint8_t *w = big.panel(p0 + p), *n = big.panel(p0 + (p + 1) % panels);
                if (v == 1) gemm_panel(w, K / 64, a[t]->q, M, C, n); else if (M == 16) gemm_v2<1>(w, K / 64, a[t]->q, C, n); else gemm_v2<2>(w, K / 64, a[t]->q, C, n); }
            s[t] = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); });
        double tot = 0; for (double x : s) tot += (double)R * panels * big.panel_bytes() / x / 1e9; printf("%s weights, %d rows, v%d: %.1f GB/s\n", panels == 32 ? "L2  " : "DRAM", M, v, tot); }
}
