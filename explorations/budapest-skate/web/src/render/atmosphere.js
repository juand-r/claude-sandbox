// Colour of the sky, the sun and the daylight, from the scattering of light in the air.
// Runs in a worker and in Node (tests).  Single scattering is integrated along each ray; light scattered more than
// once is added with the usual approximation of an even glow (Hillaire 2020).
// Lengths in km, light in units where the sun outside the atmosphere gives 1.

const R = 6360, TOP = 6460;                                        // radius of the earth and of the air
const RAY = [5.802e-3, 13.558e-3, 33.1e-3], HR = 8;                // Rayleigh scattering per km and its scale height
const HM = 1.2;                                                    // haze scale height
const OZ = [0.650e-3, 1.881e-3, 0.085e-3];                         // ozone absorption
const SUN = [1.0, 0.98, 0.95];                                     // colour of sunlight outside the air (close to white in sRGB)

const hypot = Math.hypot;
function densities(h) { return [Math.exp(-h / HR), Math.exp(-h / HM), Math.max(0, 1 - Math.abs(h - 25) / 15)]; }
function exitDistance(r, mu) {                                     // to the top of the air, or to the ground
  const g = r * r * (mu * mu - 1) + R * R;
  if (mu < 0 && g >= 0) return [-r * mu - Math.sqrt(g), true];
  return [-r * mu + Math.sqrt(Math.max(0, r * r * (mu * mu - 1) + TOP * TOP)), false];
}

export class Atmosphere {
  // haze: 1 = clean continental air, 3 = a hazy summer day
  constructor(haze = 1) {
    this.mieS = 3.996e-3 * haze; this.mieA = 0.444e-3 * haze;
    this.NT = 48; this.MT = 24;                                    // table of transmittance: angle, height
    this.T = new Float32Array(this.NT * this.MT * 3);
    for (let j = 0; j < this.MT; j++) for (let i = 0; i < this.NT; i++) {
      const h = (j / (this.MT - 1)) ** 2 * (TOP - R), x = i / (this.NT - 1) * 2 - 1, mu = Math.sign(x) * x * x * 1.0;
      this.T.set(this.integrateT(R + h, mu), (j * this.NT + i) * 3);
    }
    this.multi = this.multiTable();
  }

  integrateT(r, mu) {
    const [d, ground] = exitDistance(r, mu);
    if (ground) return [0, 0, 0];
    let a = 0, b = 0, c = 0; const n = 32;
    for (let k = 0; k < n; k++) {
      const t = d * (k + 0.5) / n, h = Math.max(0, Math.sqrt(r * r + t * t + 2 * r * t * mu) - R), [p, m, o] = densities(h);
      a += p; b += m; c += o;
    }
    const ds = d / n;
    return [0, 1, 2].map((i) => Math.exp(-ds * (RAY[i] * a + (this.mieS + this.mieA) * b + OZ[i] * c)));
  }

  transmittance(r, mu) {                                           // read from the table
    if (mu < 0 && r * r * (mu * mu - 1) + R * R > 0) return [0, 0, 0];
    const x = (Math.sign(mu) * Math.sqrt(Math.abs(mu)) * 0.5 + 0.5) * (this.NT - 1), y = Math.sqrt(Math.max(0, r - R) / (TOP - R)) * (this.MT - 1);
    const i = Math.min(this.NT - 2, Math.floor(x)), j = Math.min(this.MT - 2, Math.floor(y)), fx = x - i, fy = y - j, T = this.T, o = [0, 0, 0];
    for (let c = 0; c < 3; c++) {
      const at = (a, b) => T[((j + b) * this.NT + i + a) * 3 + c];
      o[c] = (at(0, 0) * (1 - fx) + at(1, 0) * fx) * (1 - fy) + (at(0, 1) * (1 - fx) + at(1, 1) * fx) * fy;
    }
    return o;
  }

  multiTable() {                                                   // light scattered many times, by the height of the sun, near the ground
    const n = 32, out = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      const muS = i / (n - 1) * 2 - 1, sunDir = [Math.sqrt(1 - muS * muS), muS, 0], L = [0, 0, 0], f = [0, 0, 0];
      const N = 48;
      for (let k = 0; k < N; k++) {
        const y = 1 - 2 * (k + 0.5) / N, s = Math.sqrt(1 - y * y), a = k * 2.399963, dir = [s * Math.cos(a), y, s * Math.sin(a)];
        const q = this.march(dir, sunDir, 12, 0.3, true);
        for (let c = 0; c < 3; c++) { L[c] += q.L[c] / N; f[c] += q.f[c] / N; }
      }
      for (let c = 0; c < 3; c++) out[i * 3 + c] = L[c] / (1 - f[c]);
    }
    return out;
  }

  multiAt(muS) {
    const x = (muS * 0.5 + 0.5) * 31, i = Math.min(30, Math.max(0, Math.floor(x))), f = x - i, m = this.multi;
    return [0, 1, 2].map((c) => m[i * 3 + c] * (1 - f) + m[i * 3 + 3 + c] * f);
  }

  // Light arriving from direction dir. height: of the observer in km
  march(dir, sun, steps, height, forTable = false) {
    const r0 = R + height, mu = dir[1], [dist, ground] = exitDistance(r0, mu);
    const cosS = dir[0] * sun[0] + dir[1] * sun[1] + dir[2] * sun[2];
    const pr = 3 / (16 * Math.PI) * (1 + cosS * cosS), g = 0.8;
    const pm = 3 / (8 * Math.PI) * ((1 - g * g) * (1 + cosS * cosS)) / ((2 + g * g) * (1 + g * g - 2 * g * cosS) ** 1.5);
    const iso = 1 / (4 * Math.PI), L = [0, 0, 0], T = [1, 1, 1], f = [0, 0, 0];
    let tPrev = 0;
    for (let k = 0; k < steps; k++) {
      const t1 = dist * ((k + 1) / steps) ** 2, t = (tPrev + t1) / 2, dt = t1 - tPrev; tPrev = t1;
      const x = dir[0] * t, y = r0 + dir[1] * t, z = dir[2] * t, r = hypot(x, y, z), [p, m, o] = densities(Math.max(0, r - R));
      const muS = (x * sun[0] + y * sun[1] + z * sun[2]) / r, Ts = this.transmittance(r, muS), ms = forTable ? null : this.multiAt(muS);
      for (let c = 0; c < 3; c++) {
        const sr = RAY[c] * p, sm = this.mieS * m, ext = sr + sm + this.mieA * m + OZ[c] * o, e = Math.exp(-ext * dt);
        const S = forTable ? Ts[c] * (sr + sm) * iso : Ts[c] * (sr * pr + sm * pm) + ms[c] * (sr + sm);
        L[c] += T[c] * S * (1 - e) / ext;
        if (forTable) f[c] += T[c] * (sr + sm) * (1 - e) / ext;
        T[c] *= e;
      }
    }
    if (ground) {                                                  // sunlight thrown back by the ground
      const y = r0 + dir[1] * dist, x = dir[0] * dist, z = dir[2] * dist, r = hypot(x, y, z), muS = (x * sun[0] + y * sun[1] + z * sun[2]) / r;
      if (muS > 0) { const Ts = this.transmittance(R + 0.001, muS); for (let c = 0; c < 3; c++) L[c] += T[c] * Ts[c] * muS * 0.25 / Math.PI; }
    }
    for (let c = 0; c < 3; c++) L[c] *= SUN[c];
    return { L, T, f };
  }

  sunColor(elevation, height = 0.15) {                             // direct sunlight at the ground, also when the sun is just setting
    const w = 0.27 * Math.PI / 180, out = [0, 0, 0];
    for (const o of [-0.6, 0, 0.6]) { const T = this.transmittance(R + height, Math.sin(elevation + o * w)); for (let c = 0; c < 3; c++) out[c] += T[c] * SUN[c] / 3; }
    return out;
  }

  // Map of the sky: W x H, azimuth from the sun 0..pi across, elevation from -90 to 90 degrees with more rows near the horizon.
  // Returns RGBA floats and the irradiance as spherical harmonics (in the frame where the sun stands at azimuth 0 = +x).
  sky(elevation, W = 64, H = 64, height = 0.15) {
    const sun = [Math.cos(elevation), Math.sin(elevation), 0], map = new Float32Array(W * H * 4), sh = Array.from({ length: 9 }, () => [0, 0, 0]);
    for (let j = 0; j < H; j++) {
      const v = (j + 0.5) / H * 2 - 1, el = Math.sign(v) * v * v * Math.PI / 2, y = Math.sin(el), c = Math.cos(el);
      const dEl = Math.PI / 2 * 2 * Math.abs(v) * 2 / H;           // width of the row in elevation
      for (let i = 0; i < W; i++) {
        const az = (i + 0.5) / W * Math.PI, dir = [c * Math.cos(az), y, c * Math.sin(az)], { L } = this.march(dir, sun, 20, height);
        map.set([L[0], L[1], L[2], 1], (j * W + i) * 4);
        const dw = dEl * c * (Math.PI / W);
        for (const s of [1, -1]) addSH(sh, dir[0], dir[1], dir[2] * s, L, dw);
      }
    }
    return { map, sh: irradiance(sh), W, H };
  }
}

// Real spherical harmonics up to degree 2, in the order the shader uses: 1, y, z, x, xy, yz, 3zz-1, xz, xx-yy
const K = [0.282095, 0.488603, 0.488603, 0.488603, 1.092548, 1.092548, 0.315392, 1.092548, 0.546274];
const basis = (x, y, z) => [1, y, z, x, x * y, y * z, 3 * z * z - 1, x * z, x * x - y * y];
export function addSH(sh, x, y, z, L, dw) {
  const b = basis(x, y, z);
  for (let i = 0; i < 9; i++) for (let c = 0; c < 3; c++) sh[i][c] += L[c] * b[i] * K[i] * dw;
}
export function irradiance(sh) {                                   // convolve with the cosine, divide by pi: albedo * result = radiance
  const A = [1, 2 / 3, 2 / 3, 2 / 3, 0.25, 0.25, 0.25, 0.25, 0.25];
  return sh.map((c, i) => c.map((v) => v * A[i] * K[i]));
}
export const evalSH = (sh, x, y, z) => { const b = basis(x, y, z); return [0, 1, 2].map((c) => b.reduce((s, v, i) => s + v * sh[i][c], 0)); };

// Position of the sun and the moon over Budapest.  Civil time (CET, CEST in summer).
export function sunPosition(day, hour, lat = 47.4979, lon = 19.0402) {
  const summer = day >= 88 && day < 299 ? 1 : 0, utc = hour - 1 - summer, g = 2 * Math.PI / 365 * (day - 1 + (utc - 12) / 24);
  const eq = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const dec = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const ha = ((utc * 60 + eq + 4 * lon) / 4 - 180) * Math.PI / 180, la = lat * Math.PI / 180;
  const sinEl = Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(ha);
  const el = Math.asin(sinEl), az = Math.atan2(-Math.sin(ha) * Math.cos(dec), Math.sin(dec) * Math.cos(la) - Math.cos(dec) * Math.cos(ha) * Math.sin(la));
  return { elevation: el, azimuth: az, dir: [Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)] };   // azimuth from north, clockwise
}
