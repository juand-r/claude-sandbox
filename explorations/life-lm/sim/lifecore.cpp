// Dense bit-parallel Game of Life on a rectangle (dead boundary), AVX-512.
// One bit per cell; bit x of row y is word y*stride + 1 + x/64, bit x%64.
// Each row has one zero guard word on each side; rows 0 and h+1 are guards.
#include <immintrin.h>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <vector>
typedef uint64_t u64;

struct Grid { long w, h, words, stride; u64 *a, *b, *s0, *s1; };

static u64 *alloc(long n) { u64 *p = (u64 *)aligned_alloc(64, ((n * 8 + 127) / 64) * 64); memset(p, 0, ((n * 8 + 127) / 64) * 64); return p; }

extern "C" {
Grid *lc_new(long w, long h) {
  Grid *g = new Grid; g->w = w; g->h = h; g->words = (w + 63) / 64;
  long vec = (g->words + 7) / 8 * 8;            // full 512-bit vectors per row
  g->words = vec; g->stride = vec + 8;           // guard words between rows
  long n = g->stride * (h + 2) + 16;
  g->a = alloc(n); g->b = alloc(n); g->s0 = alloc(n); g->s1 = alloc(n);
  return g;
}
void lc_free(Grid *g) { free(g->a); free(g->b); free(g->s0); free(g->s1); delete g; }
long lc_words(Grid *g) { return g->words; }
void lc_set(Grid *g, const u64 *in) { for (long y = 0; y < g->h; y++) memcpy(g->a + (y + 1) * g->stride + 4, in + y * g->words, g->words * 8); }
void lc_get(Grid *g, u64 *out) { for (long y = 0; y < g->h; y++) memcpy(out + y * g->words, g->a + (y + 1) * g->stride + 4, g->words * 8); }

void lc_step(Grid *g, long gens) {
  const long st = g->stride, W = g->words, H = g->h;
  // mask for the last partial vector so cells beyond w stay dead
  std::vector<u64> mask(W, ~0ULL);
  for (long i = 0; i < W; i++) { long lo = i * 64; if (lo >= g->w) mask[i] = 0; else if (lo + 64 > g->w) mask[i] = (1ULL << (g->w - lo)) - 1; }
  for (long t = 0; t < gens; t++) {
    u64 *a = g->a, *b = g->b, *s0 = g->s0, *s1 = g->s1;
    for (long y = 0; y < H + 2; y++) {
      u64 *r = a + y * st + 4, *p = s0 + y * st + 4, *q = s1 + y * st + 4;
      for (long i = 0; i < W; i += 8) {
        __m512i c = _mm512_loadu_si512(r + i), l = _mm512_loadu_si512(r + i - 1), n = _mm512_loadu_si512(r + i + 1);
        __m512i L = _mm512_shldi_epi64(c, l, 1), R = _mm512_shrdi_epi64(c, n, 1);
        _mm512_storeu_si512(p + i, _mm512_ternarylogic_epi64(c, L, R, 0x96));
        _mm512_storeu_si512(q + i, _mm512_ternarylogic_epi64(c, L, R, 0xE8));
      }
    }
    for (long y = 1; y <= H; y++) {
      u64 *u0 = s0 + (y - 1) * st + 4, *m0 = s0 + y * st + 4, *d0 = s0 + (y + 1) * st + 4;
      u64 *u1 = s1 + (y - 1) * st + 4, *m1 = s1 + y * st + 4, *d1 = s1 + (y + 1) * st + 4;
      u64 *r = a + y * st + 4, *o = b + y * st + 4;
      for (long i = 0; i < W; i += 8) {
        __m512i A0 = _mm512_loadu_si512(u0 + i), B0 = _mm512_loadu_si512(m0 + i), C0 = _mm512_loadu_si512(d0 + i);
        __m512i A1 = _mm512_loadu_si512(u1 + i), B1 = _mm512_loadu_si512(m1 + i), C1 = _mm512_loadu_si512(d1 + i);
        __m512i a0 = _mm512_ternarylogic_epi64(A0, B0, C0, 0x96), c0 = _mm512_ternarylogic_epi64(A0, B0, C0, 0xE8);
        __m512i t1 = _mm512_ternarylogic_epi64(A1, B1, C1, 0x96), t2 = _mm512_ternarylogic_epi64(A1, B1, C1, 0xE8);
        __m512i low = _mm512_xor_si512(t1, c0), car = _mm512_and_si512(t1, c0);
        __m512i three = _mm512_ternarylogic_epi64(a0, low, t2, 0x40);              // a0 & low & ~t2
        __m512i two = _mm512_andnot_si512(_mm512_or_si512(a0, low), _mm512_xor_si512(t2, car));
        __m512i c = _mm512_loadu_si512(r + i);
        __m512i res = _mm512_ternarylogic_epi64(three, two, c, 0xF8);              // three | (two & c)
        _mm512_storeu_si512(o + i, _mm512_and_si512(res, _mm512_loadu_si512(mask.data() + i)));
      }
    }
    g->a = b; g->b = a;
  }
}
}
