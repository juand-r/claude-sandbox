// Training kernels for a rate network on a fixed sparse wiring diagram.
//
// Model, for neuron i at tick t (batch element b implicit):
//   u_i   = sum_j W_ij x_j(t-1) + bias_i + E[c][slot_i]   (last term only for input neurons)
//   y_i   = r / (1 + r),  r = max(u_i, 0)                (saturating rate in [0, 1))
//   x_i(t) = x_i(t-1) + a_i (y_i - x_i(t-1))             (leak a_i in (0, 1))
//
// Layout: every state array is [n][B] floats, neuron-major, batch contiguous.
// B = 16 * NB.  W is given twice: CSR (rows = postsynaptic) for the forward pass and
// CSC (rows = presynaptic) for the backward pass, with values in each order.
// States kept for the backward pass are stored as S: float, or _Float16 when STORE16.
#include <immintrin.h>
#include <cstdint>
#include <cstring>

#ifdef STORE16
typedef uint16_t S;
static inline __m512 ld(const S *p) { return _mm512_cvtph_ps(_mm256_loadu_si256((const __m256i *)p)); }
static inline void st(S *p, __m512 v) { _mm256_storeu_si256((__m256i *)p, _mm512_cvtps_ph(v, _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC)); }
#else
typedef float S;
static inline __m512 ld(const S *p) { return _mm512_loadu_ps(p); }
static inline void st(S *p, __m512 v) { _mm512_storeu_ps(p, v); }
#endif

template <int NB>
static void fwd(long n, const int32_t *ptr, const int32_t *col, const float *w, const float *bias, const float *a,
                const int32_t *slot, const float *E, const int32_t *cidx, const float *xp, float *xn, S *xs, S *ys) {
  const long B = 16 * NB;
  const __m512 one = _mm512_set1_ps(1.f), zero = _mm512_setzero_ps();
#pragma omp parallel for schedule(dynamic, 256)
  for (long i = 0; i < n; i++) {
    __m512 acc[NB];
    for (int v = 0; v < NB; v++) acc[v] = _mm512_set1_ps(bias[i]);
    for (int32_t k = ptr[i]; k < ptr[i + 1]; k++) {
      const __m512 wk = _mm512_set1_ps(w[k]);
      const float *xr = xp + (long)col[k] * B;
      for (int v = 0; v < NB; v++) acc[v] = _mm512_fmadd_ps(wk, _mm512_loadu_ps(xr + 16 * v), acc[v]);
    }
    if (slot[i] >= 0)
      for (int v = 0; v < NB; v++)
        acc[v] = _mm512_add_ps(acc[v], _mm512_i32gather_ps(_mm512_loadu_si512(cidx + 16 * v), E + slot[i], 4));
    const __m512 ai = _mm512_set1_ps(a[i]);
    for (int v = 0; v < NB; v++) {
      const __m512 r = _mm512_max_ps(acc[v], zero);
      const __m512 y = _mm512_div_ps(r, _mm512_add_ps(one, r));
      const __m512 x0 = _mm512_loadu_ps(xp + i * B + 16 * v);
      const __m512 x1 = _mm512_fmadd_ps(ai, _mm512_sub_ps(y, x0), x0);
      _mm512_storeu_ps(xn + i * B + 16 * v, x1);
      if (xs) st(xs + i * B + 16 * v, x1);
      if (ys) st(ys + i * B + 16 * v, y);
    }
  }
}

// Backward through one tick.  gx = dL/dx(t) on entry; gxp receives dL/dx(t-1).
// xprev = stored x(t-1), y = stored y(t).  Accumulates gWc (CSC order), gbias, ga, gE.
template <int NB>
static void bwd(long n, const int32_t *cptr, const int32_t *crow, const float *wc, const float *a, const int32_t *slot,
                const int32_t *cidx, const S *xprev, const S *y, const float *gx, float *gu, float *gxp, float *gWc,
                float *gbias, float *ga, float *gE) {
  const long B = 16 * NB;
  const __m512 one = _mm512_set1_ps(1.f), zero = _mm512_setzero_ps();
#pragma omp parallel for schedule(static, 512)
  for (long i = 0; i < n; i++) {
    const __m512 ai = _mm512_set1_ps(a[i]), bi = _mm512_set1_ps(1.f - a[i]);
    __m512 sb = zero, sa = zero;
    for (int v = 0; v < NB; v++) {
      const long o = i * B + 16 * v;
      const __m512 g = _mm512_loadu_ps(gx + o), yv = ld(y + o), xv = ld(xprev + o);
      const __m512 om = _mm512_sub_ps(one, yv);
      const __m512 d = _mm512_maskz_mov_ps(_mm512_cmp_ps_mask(yv, zero, _CMP_GT_OQ), _mm512_mul_ps(om, om));
      const __m512 u = _mm512_mul_ps(_mm512_mul_ps(ai, g), d);
      _mm512_storeu_ps(gu + o, u);
      sb = _mm512_add_ps(sb, u);
      sa = _mm512_fmadd_ps(g, _mm512_sub_ps(yv, xv), sa);
      _mm512_storeu_ps(gxp + o, _mm512_mul_ps(bi, g));
    }
    gbias[i] += _mm512_reduce_add_ps(sb);
    ga[i] += _mm512_reduce_add_ps(sa);
    if (slot[i] >= 0)
      for (long b = 0; b < B; b++) gE[cidx[b] + slot[i]] += gu[i * B + b];
  }
#pragma omp parallel for schedule(dynamic, 256)
  for (long j = 0; j < n; j++) {
    __m512 xj[NB], acc[NB];
    for (int v = 0; v < NB; v++) { xj[v] = ld(xprev + j * B + 16 * v); acc[v] = zero; }
    for (int32_t k = cptr[j]; k < cptr[j + 1]; k++) {
      const float *g = gu + (long)crow[k] * B;
      const __m512 wk = _mm512_set1_ps(wc[k]);
      __m512 dot = zero;
      for (int v = 0; v < NB; v++) {
        const __m512 gv = _mm512_loadu_ps(g + 16 * v);
        dot = _mm512_fmadd_ps(gv, xj[v], dot);
        acc[v] = _mm512_fmadd_ps(wk, gv, acc[v]);
      }
      gWc[k] += _mm512_reduce_add_ps(dot);
    }
    for (int v = 0; v < NB; v++) {
      float *o = gxp + j * B + 16 * v;
      _mm512_storeu_ps(o, _mm512_add_ps(_mm512_loadu_ps(o), acc[v]));
    }
  }
}

#define DISPATCH(F, ...)                     \
  switch (nb) {                              \
    case 1: F<1>(__VA_ARGS__); return 0;     \
    case 2: F<2>(__VA_ARGS__); return 0;     \
    case 4: F<4>(__VA_ARGS__); return 0;     \
    case 8: F<8>(__VA_ARGS__); return 0;     \
  }                                          \
  return -1;

extern "C" {
int store_bytes() { return sizeof(S); }
int fly_fwd(long nb, long n, const int32_t *ptr, const int32_t *col, const float *w, const float *bias, const float *a,
            const int32_t *slot, const float *E, const int32_t *cidx, const float *xp, float *xn, S *xs, S *ys) {
  DISPATCH(fwd, n, ptr, col, w, bias, a, slot, E, cidx, xp, xn, xs, ys)
}
int fly_bwd(long nb, long n, const int32_t *cptr, const int32_t *crow, const float *wc, const float *a,
            const int32_t *slot, const int32_t *cidx, const S *xprev, const S *y, const float *gx, float *gu, float *gxp,
            float *gWc, float *gbias, float *ga, float *gE) {
  DISPATCH(bwd, n, cptr, crow, wc, a, slot, cidx, xprev, y, gx, gu, gxp, gWc, gbias, ga, gE)
}
}
