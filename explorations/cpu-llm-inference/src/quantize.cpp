// Q4_0 quantization for py/convert_qwen3.py (shared library, called through ctypes). Blocks of 32 weights, w = d * q, q in [-8, 7].
// Tries several scales per block and keeps the one with the smallest squared error; returns the sum of these errors.
#include <cmath>
#include <cstdint>
#include <cstring>
#include <initializer_list>
extern "C" double quantize_q4_0(const float* x, int64_t blocks, uint8_t* out) {
    double total = 0;
#pragma omp parallel for reduction(+ : total) schedule(static)
    for (int64_t b = 0; b < blocks; b++) {
        const float* w = x + b * 32; float top = 0, best = 1e30f, bd = 0; int8_t bq[32] = {};
        for (int i = 0; i < 32; i++) if (fabsf(w[i]) > fabsf(top)) top = w[i];
        for (float s : {-1 / 8.f, 1 / 7.5f}) for (int k = 0; k < 17; k++) {
            float d = top * s * (0.65f + 0.025f * k); if (d == 0) break; const float id = 1 / d; float q[32], xq = 0, qq = 0, e = 0;
            for (int i = 0; i < 32; i++) { q[i] = std::fmin(std::fmax(std::nearbyint(w[i] * id), -8.f), 7.f); xq += w[i] * q[i]; qq += q[i] * q[i]; }
            if (qq == 0) continue; d = xq / qq;  // the best scale for these codes
            for (int i = 0; i < 32; i++) e += (w[i] - d * q[i]) * (w[i] - d * q[i]);
            if (e < best) { best = e; bd = d; for (int i = 0; i < 32; i++) bq[i] = (int8_t)q[i]; }
        }
        if (top != 0) total += best;
        uint8_t* o = out + b * 18; const _Float16 h = (_Float16)bd; memcpy(o, &h, 2); for (int j = 0; j < 16; j++) o[2 + j] = (bq[j] + 8) | (bq[16 + j] + 8) << 4;
    }
    return total;
}
