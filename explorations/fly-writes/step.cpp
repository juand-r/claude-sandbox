// y = W x for CSR W (n x n) and dense x (n x B, row major), B a multiple of 16.
#include <immintrin.h>
#include <cstdint>
extern "C" void spmm(long n, const int32_t *ptr, const int32_t *col, const float *val, const float *x, float *y, long B) {
#pragma omp parallel for schedule(dynamic, 512)
  for (long i = 0; i < n; i++)
    for (long b = 0; b < B; b += 16) {
      __m512 s = _mm512_setzero_ps();
      for (int32_t k = ptr[i]; k < ptr[i + 1]; k++) s = _mm512_fmadd_ps(_mm512_set1_ps(val[k]), _mm512_loadu_ps(x + (long)col[k] * B + b), s);
      _mm512_storeu_ps(y + i * B + b, s);
    }
}
