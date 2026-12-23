/* Flights of B independent gravitational systems in the precision REAL: the same kick-drift-kick
   leapfrog as orrery/flight.py, written as plain loops over pairs of bodies. Besides the flight
   it can add up, along the way, the potentials phi = dV/dm (at each body) and psi = dV/dmsrc (at
   each pinned source), which the echo needs for the gradients of the masses; it does not
   differentiate anything. The echo (orrery/flight.py) calls it as a black box, forwards only.

   System: N moving bodies, of which the first `big` attract and are attracted by every other
   body (pairs of light bodies do not interact), and P pinned sources. Softened gravity, G = 1.
   Compiled and loaded by orrery/nbody.py, once with REAL = double and once with REAL = float. */
#include <math.h>
#include <stdlib.h>
#include <string.h>

/* 1 / sqrt(r2). In double precision: a single-precision estimate (error about 1e-7) and two
   Newton steps, which bring it to rounding error. Measured gain: reader- and writer-like flights in
   double precision (one thread) are 1.15 to 1.20 times slower with a plain 1.0 / sqrt(r2). */
static inline REAL inverse_sqrt(REAL r2)
{
    REAL y = (REAL)(1.0f / sqrtf((float)r2));
    if (sizeof(REAL) == sizeof(float)) return y;
    y = y * ((REAL)1.5 - (REAL)0.5 * r2 * y * y);
    return y * ((REAL)1.5 - (REAL)0.5 * r2 * y * y);
}

typedef struct {
    REAL *x, *y, *z, *vx, *vy, *vz, *ax, *ay, *az, *m, *phi;   /* moving bodies (n) */
    REAL *sx, *sy, *sz, *sm, *psi;                             /* pinned sources (np) */
} System;

/* Accelerations. With slopes also phi[i] = dV/dm_i (the potential at body i) and
   psi[p] = dV/dsm_p, the derivatives of the potential energy with respect to the masses. */
static inline __attribute__((always_inline))
void look(const System *s, long n, long big, long np, REAL e2, const int slopes)
{
    REAL *restrict x = s->x, *restrict y = s->y, *restrict z = s->z, *restrict m = s->m;
    REAL *restrict ax = s->ax, *restrict ay = s->ay, *restrict az = s->az;
    REAL *restrict phi = s->phi, *restrict psi = s->psi;
    REAL *restrict sx = s->sx, *restrict sy = s->sy, *restrict sz = s->sz, *restrict sm = s->sm;
    memset(ax, 0, n * sizeof(REAL));
    memset(ay, 0, n * sizeof(REAL));
    memset(az, 0, n * sizeof(REAL));
    if (slopes) {
        memset(phi, 0, n * sizeof(REAL));
        memset(psi, 0, np * sizeof(REAL));
    }
    for (long i = 0; i < big; i++) {               /* each interacting pair once: i < j, i massive */
        const REAL xi = x[i], yi = y[i], zi = z[i], mi = m[i];
        REAL axi = 0, ayi = 0, azi = 0, pi = 0;
        #pragma omp simd reduction(+ : axi, ayi, azi, pi)
        for (long j = i + 1; j < n; j++) {
            const REAL dx = x[j] - xi, dy = y[j] - yi, dz = z[j] - zi;
            const REAL inv = inverse_sqrt(dx * dx + dy * dy + dz * dz + e2);
            const REAL inv3 = inv * inv * inv, on_i = m[j] * inv3, on_j = mi * inv3;
            axi += on_i * dx;
            ayi += on_i * dy;
            azi += on_i * dz;
            ax[j] -= on_j * dx;                    /* Newton's third law */
            ay[j] -= on_j * dy;
            az[j] -= on_j * dz;
            if (slopes) {
                pi += m[j] * inv;
                phi[j] -= mi * inv;
            }
        }
        ax[i] += axi;
        ay[i] += ayi;
        az[i] += azi;
        if (slopes) phi[i] -= pi;
    }
    if (np == 0) return;
    for (long i = 0; i < n; i++) {
        const REAL xi = x[i], yi = y[i], zi = z[i], mi = m[i];
        REAL axi = 0, ayi = 0, azi = 0, pi = 0;
        #pragma omp simd reduction(+ : axi, ayi, azi, pi)
        for (long p = 0; p < np; p++) {
            const REAL dx = sx[p] - xi, dy = sy[p] - yi, dz = sz[p] - zi;
            const REAL inv = inverse_sqrt(dx * dx + dy * dy + dz * dz + e2);
            const REAL f = sm[p] * inv * inv * inv;
            axi += f * dx;
            ayi += f * dy;
            azi += f * dz;
            if (slopes) {
                pi += sm[p] * inv;
                psi[p] -= mi * inv;
            }
        }
        ax[i] += axi;
        ay[i] += ayi;
        az[i] += azi;
        if (slopes) phi[i] -= pi;
    }
}

static inline __attribute__((always_inline))
void fly_one(const System *s, long n, long big, long np, REAL e2, REAL dt, long n_steps,
             REAL *restrict pi_m, REAL *restrict pi_s, const int slopes)
{
    const REAL half = (REAL)0.5 * dt;
    look(s, n, big, np, e2, slopes);
    for (long step = 0; step < n_steps; step++) {
        #pragma omp simd
        for (long i = 0; i < n; i++) {
            s->vx[i] += half * s->ax[i];
            s->vy[i] += half * s->ay[i];
            s->vz[i] += half * s->az[i];
            s->x[i] += dt * s->vx[i];
            s->y[i] += dt * s->vy[i];
            s->z[i] += dt * s->vz[i];
        }
        if (slopes) {
            for (long i = 0; i < n; i++)
                pi_m[i] += half * (s->vx[i] * s->vx[i] + s->vy[i] * s->vy[i] + s->vz[i] * s->vz[i]) - half * s->phi[i];
            for (long p = 0; p < np; p++) pi_s[p] -= half * s->psi[p];
        }
        look(s, n, big, np, e2, slopes);
        #pragma omp simd
        for (long i = 0; i < n; i++) {
            s->vx[i] += half * s->ax[i];
            s->vy[i] += half * s->ay[i];
            s->vz[i] += half * s->az[i];
        }
        if (slopes) {
            for (long i = 0; i < n; i++) pi_m[i] -= half * s->phi[i];
            for (long p = 0; p < np; p++) pi_s[p] -= half * s->psi[p];
        }
    }
}

/* q, v: (B, N, 3), overwritten by the final state. m: (B, N). src: (B, P, 3), msrc: (B, P).
   pi_m: (B, N) and pi_s: (B, P) receive the accumulated slopes, or both are NULL.
   Returns 0, or 1 if memory could not be allocated. */
int fly_batch(long B, long N, long big, long P, REAL *q, REAL *v, const REAL *m,
              const REAL *src, const REAL *msrc, REAL eps, REAL dt, long n_steps,
              REAL *pi_m, REAL *pi_s, int threads)
{
    const long stride_n = (N + 15) / 16 * 16, stride_p = (P + 15) / 16 * 16;   /* 64-byte columns */
    int failed = 0;
    #pragma omp parallel for schedule(dynamic, 1) num_threads(threads) reduction(| : failed)
    for (long b = 0; b < B; b++) {
        REAL *mem = aligned_alloc(64, (11 * stride_n + 5 * stride_p) * sizeof(REAL));
        if (!mem) { failed |= 1; continue; }
        REAL *cols[16];
        for (int k = 0; k < 16; k++)
            cols[k] = k < 11 ? mem + k * stride_n : mem + 11 * stride_n + (k - 11) * stride_p;
        System s = {cols[0], cols[1], cols[2], cols[3], cols[4], cols[5], cols[6], cols[7], cols[8],
                    cols[9], cols[10], cols[11], cols[12], cols[13], cols[14], cols[15]};
        for (long i = 0; i < N; i++) {
            const REAL *qi = q + 3 * (b * N + i), *vi = v + 3 * (b * N + i);
            s.x[i] = qi[0]; s.y[i] = qi[1]; s.z[i] = qi[2];
            s.vx[i] = vi[0]; s.vy[i] = vi[1]; s.vz[i] = vi[2];
            s.m[i] = m[b * N + i];
        }
        long np = P;
        if (!pi_m)                                 /* sources without mass exert no force */
            while (np > 0 && msrc[b * P + np - 1] == 0.0) np--;
        for (long p = 0; p < np; p++) {
            const REAL *sp = src + 3 * (b * P + p);
            s.sx[p] = sp[0]; s.sy[p] = sp[1]; s.sz[p] = sp[2];
            s.sm[p] = msrc[b * P + p];
        }
        if (pi_m) {
            memset(pi_m + b * N, 0, N * sizeof(REAL));
            if (P) memset(pi_s + b * P, 0, P * sizeof(REAL));
            fly_one(&s, N, big, np, eps * eps, dt, n_steps, pi_m + b * N, P ? pi_s + b * P : NULL, 1);
        } else {
            fly_one(&s, N, big, np, eps * eps, dt, n_steps, NULL, NULL, 0);
        }
        for (long i = 0; i < N; i++) {
            REAL *qi = q + 3 * (b * N + i), *vi = v + 3 * (b * N + i);
            qi[0] = s.x[i]; qi[1] = s.y[i]; qi[2] = s.z[i];
            vi[0] = s.vx[i]; vi[1] = s.vy[i]; vi[2] = s.vz[i];
        }
        free(mem);
    }
    return failed;
}
