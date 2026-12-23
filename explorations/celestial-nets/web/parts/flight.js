// One gravitational flight and its echo: the JavaScript version of orrery/flight.py.
// A system is {n, big, q, v, m, np, src, msrc}: n moving bodies, of which the first `big` attract
// and are attracted by every other body (light bodies do not see each other), and np pinned
// sources. q, v, src are flat arrays x0 y0 z0 x1 ...; m, msrc are masses; G = 1. Checked against
// PyTorch by web/verify_flight.py.
const Gravity = (() => {
  // Accelerations a; with phi and psi also dV/dm of the bodies and dV/dmsrc of the sources.
  function look(s, q, a, eps2, phi, psi) {
    const { n, big, m, np, src, msrc } = s;
    a.fill(0);
    if (phi) { phi.fill(0); psi.fill(0); }
    for (let i = 0; i < big; i++) {
      const x = q[3 * i], y = q[3 * i + 1], z = q[3 * i + 2], mi = m[i];
      let ax = 0, ay = 0, az = 0, f = 0;
      for (let j = i + 1, k = 3 * j; j < n; j++, k += 3) {
        const dx = q[k] - x, dy = q[k + 1] - y, dz = q[k + 2] - z;
        const r2 = dx * dx + dy * dy + dz * dz + eps2, inv = 1 / Math.sqrt(r2), inv3 = inv / r2;
        const onI = m[j] * inv3, onJ = mi * inv3;
        ax += onI * dx; ay += onI * dy; az += onI * dz;
        a[k] -= onJ * dx; a[k + 1] -= onJ * dy; a[k + 2] -= onJ * dz;
        if (phi) { f += m[j] * inv; phi[j] -= mi * inv; }
      }
      a[3 * i] += ax; a[3 * i + 1] += ay; a[3 * i + 2] += az;
      if (phi) phi[i] -= f;
    }
    if (np) for (let i = 0; i < n; i++) {
      const x = q[3 * i], y = q[3 * i + 1], z = q[3 * i + 2], mi = m[i];
      let ax = 0, ay = 0, az = 0, f = 0;
      for (let p = 0, k = 0; p < np; p++, k += 3) {
        const dx = src[k] - x, dy = src[k + 1] - y, dz = src[k + 2] - z;
        const r2 = dx * dx + dy * dy + dz * dz + eps2, inv = 1 / Math.sqrt(r2), w = msrc[p] * inv / r2;
        ax += w * dx; ay += w * dy; az += w * dz;
        if (phi) { f += msrc[p] * inv; psi[p] -= mi * inv; }
      }
      a[3 * i] += ax; a[3 * i + 1] += ay; a[3 * i + 2] += az;
      if (phi) phi[i] -= f;
    }
  }

  // Kick-drift-kick leapfrog. opt: {eps, dt, steps, path, slopes}. Returns the final {q, v}, with
  // path the positions at every step, with slopes the momenta piM, piS that collect the
  // gradients with respect to the masses.
  function fly(s, { eps, dt, steps, path = false, slopes = false }) {
    const N = 3 * s.n, half = dt / 2, eps2 = eps * eps;
    const q = Float64Array.from(s.q), v = Float64Array.from(s.v), a = new Float64Array(N);
    const phi = slopes ? new Float64Array(s.n) : null, psi = slopes ? new Float64Array(s.np) : null;
    const piM = slopes ? new Float64Array(s.n) : null, piS = slopes ? new Float64Array(s.np) : null;
    const trail = path ? new Float32Array((steps + 1) * N) : null;
    if (path) trail.set(q, 0);
    const kickSlopes = () => {
      for (let i = 0; i < s.n; i++) piM[i] -= half * phi[i];
      for (let p = 0; p < s.np; p++) piS[p] -= half * psi[p];
    };
    look(s, q, a, eps2, phi, psi);
    for (let t = 1; t <= steps; t++) {
      if (slopes) kickSlopes();
      for (let k = 0; k < N; k++) { v[k] += half * a[k]; q[k] += dt * v[k]; }
      if (slopes) for (let i = 0; i < s.n; i++) piM[i] += half * (v[3 * i] ** 2 + v[3 * i + 1] ** 2 + v[3 * i + 2] ** 2);
      look(s, q, a, eps2, phi, psi);
      for (let k = 0; k < N; k++) v[k] += half * a[k];
      if (slopes) kickSlopes();
      if (path) trail.set(q, t * N);
    }
    return { q, v, path: trail, piM, piS, steps };
  }

  // The echo: given the flight's end and the slopes gq = dL/dq, gv = dL/dv of a loss there, fly the
  // time-reversed end state with a small error signal and read the gradient of L with respect to
  // the launch (q, v), the masses m and the source masses msrc off the miss at arrival. One
  // echo, compared with the outward flight (which must have been flown with slopes).
  const STEP = 10 * Math.sqrt(2 ** -52);
  function echo(s, out, gq, gv, opt) {
    const { n, m } = s, N = 3 * n;
    let size = 0;
    for (let k = 0; k < N; k++) size = Math.max(size, Math.abs(gq[k]) / m[k / 3 | 0], gv ? Math.abs(gv[k]) / m[k / 3 | 0] : 0);
    const delta = STEP / (size || 1);
    const start = { ...s, q: new Float64Array(N), v: new Float64Array(N) };
    for (let k = 0; k < N; k++) {
      const mk = m[k / 3 | 0];
      start.q[k] = out.q[k] - (gv ? delta * gv[k] / mk : 0);
      start.v[k] = -out.v[k] - delta * gq[k] / mk;
    }
    const back = fly(start, { ...opt, slopes: true });
    const dq = new Float64Array(N), dv = new Float64Array(N), dm = new Float64Array(n), dsrc = new Float64Array(s.np);
    for (let k = 0; k < N; k++) {
      const mk = m[k / 3 | 0];
      dq[k] = -mk * (back.v[k] + s.v[k]) / delta;
      dv[k] = -mk * (back.q[k] - s.q[k]) / delta;
    }
    for (let i = 0; i < n; i++) {
      dm[i] = -(back.piM[i] - out.piM[i]) / delta;
      for (let k = 3 * i; k < 3 * i + 3; k++) dm[i] += (s.v[k] * dv[k] - (gv ? gv[k] * out.v[k] : 0)) / m[i];
    }
    for (let p = 0; p < s.np; p++) dsrc[p] = -(back.piS[p] - out.piS[p]) / delta;
    return { dq, dv, dm, dsrc, back, delta };
  }
  return { fly, echo };
})();
