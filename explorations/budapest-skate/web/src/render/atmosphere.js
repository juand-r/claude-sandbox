// Colour of the sky, the sun and the daylight, from the scattering of light in the air.
// Runs in a worker and in Node (tests).  Single scattering is integrated along each ray; light scattered more than
// once is added with the usual approximation of an even glow (Hillaire 2020).
// Light scattered once by haze is kept apart: it changes so fast around the sun that the shader has to put in the direction itself.
// Lengths in km, light in units where the sun outside the atmosphere gives 1.

const R = 6360, TOP = 6460;                                        // radius of the earth and of the air
// The three numbers stand for wavelengths of 635, 550 and 455 nm: with these, light scattered by clean air gets the colour in sRGB that the full
// spectrum gives (the often used 680, 550 and 440 nm make the day too violet and the evening too red).
export const RAY = [7.63e-3, 13.56e-3, 28.9e-3], HR = 8;           // Rayleigh scattering per km and its scale height
export const HM = 1.2;                                             // haze scale height
export const HAZE_COLOR = [0.83, 1, 1.28];                         // small particles stop blue light more than red (Angstrom exponent 1.3)
const OZ = [2.9e-3, 1.88e-3, 0.11e-3];                             // ozone absorption, strongest in orange: it makes the blue hour blue
const SUN = [1.0, 0.98, 0.95];                                     // colour of sunlight outside the air (close to white in sRGB)

// How haze throws light: mostly forward, with a small bright patch around the sun.  The same numbers go into the shader (SKY_LOOKUP).
export const HAZE_LOBES = [[0.90, 0.72], [0.10, 0.94]];              // share, direction (Henyey-Greenstein g)
export function hazePhase(c) { let s = 0; for (const [w, g] of HAZE_LOBES) s += w * (1 - g * g) / (4 * Math.PI * (1 + g * g - 2 * g * c) ** 1.5); return s; }

const hypot = Math.hypot;
function densities(h) { return [Math.exp(-h / HR), Math.exp(-h / HM), Math.max(0, 1 - Math.abs(h - 25) / 15)]; }
function exitDistance(r, mu) {                                     // to the top of the air, or to the ground
  const g = r * r * (mu * mu - 1) + R * R;
  if (mu < 0 && g >= 0) return [-r * mu - Math.sqrt(g), true];
  return [-r * mu + Math.sqrt(Math.max(0, r * r * (mu * mu - 1) + TOP * TOP)), false];
}

const horizon = (r) => -Math.sqrt(Math.max(0, 1 - (R / r) ** 2));  // sine of the angle under which a place sees the horizon
const LEVELS = [0, 1, 3, 6, 10, 16, 25, 45], MULTI = 25;           // km; steps for the height of the sun, dense around the horizon

// Air along a ray to the top, as a multiple of the air straight up, for density falling off with height H (Schueler's fit of the Chapman function)
function airmass(r, mu, H) {
  const x = r / H, c = Math.sqrt(Math.PI / 2 * x);
  if (mu >= 0) return c / ((c - 1) * mu + 1);
  const x0 = x * Math.sqrt(1 - mu * mu);
  return 2 * Math.sqrt(Math.PI / 2 * x0) * Math.exp(x - x0) - c / (1 - (c - 1) * mu);
}

// Pictures and memory show the sky with more colour than a light meter does.
const VIVID = 1.35, vivid = (c) => { const l = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; for (let i = 0; i < 3; i++) c[i] = Math.max(l + VIVID * (c[i] - l), 0.02 * l); };

// The tone curve of the picture turns bright orange light into lemon yellow.  Low sunlight is made redder than it is, so that it arrives golden on the screen;
// the light of the sky is left alone, so that shadows stay blue.
const GOLD = [1.08, 0.78, 0.60];
export function golden(elevation) {
  const e = elevation * 180 / Math.PI, step = (a, b) => { const t = Math.min(1, Math.max(0, (e - a) / (b - a))); return t * t * (3 - 2 * t); }, k = step(18, 8) * step(-3, 2);
  return GOLD.map((v) => 1 + (v - 1) * k);
}

export class Atmosphere {
  // haze: optical depth of the haze straight up in green light. 0.06 very clean, 0.1 a clear day in Budapest, 0.2 a hazy summer day
  constructor(haze = 0.1) {
    this.mieS = HAZE_COLOR.map((c) => 0.93 * haze / HM * c); this.mieA = HAZE_COLOR.map((c) => 0.07 * haze / HM * c);
    this.NT = 48; this.MT = 24;                                    // table of transmittance: angle above the horizon of that place, height
    this.T = new Float32Array(this.NT * this.MT * 3);
    for (let j = 0; j < this.MT; j++) for (let i = 0; i < this.NT; i++) {
      const r = R + (j / (this.MT - 1)) ** 2 * (TOP - R), low = horizon(r);
      this.T.set(this.integrateT(r, low + (1 - low) * (i / (this.NT - 1)) ** 2), (j * this.NT + i) * 3);
    }
    this.multi = this.multiTable();
  }

  integrateT(r, mu) {                                              // share of the light that comes through from outside
    const d = -r * mu + Math.sqrt(Math.max(0, r * r * (mu * mu - 1) + TOP * TOP)), n = 40, h = r - R; let o = 0;
    for (let k = 0; k < n; k++) { const t = d * (k + 0.5) / n; o += densities(Math.max(0, Math.sqrt(r * r + t * t + 2 * r * t * mu) - R))[2]; }
    const p = HR * Math.exp(-h / HR) * airmass(r, mu, HR), m = HM * Math.exp(-h / HM) * airmass(r, mu, HM);
    return [0, 1, 2].map((i) => Math.exp(-(RAY[i] * p + (this.mieS[i] + this.mieA[i]) * m + OZ[i] * o * d / n)));
  }

  transmittance(r, mu) {                                           // read from the table; soft where the disc of the sun touches the horizon
    const low = horizon(r), rise = (mu - low + 0.0047) / 0.0094, o = [0, 0, 0];
    if (rise <= 0) return o;
    const x = Math.sqrt(Math.max(0, mu - low) / (1 - low)) * (this.NT - 1), y = Math.sqrt(Math.max(0, r - R) / (TOP - R)) * (this.MT - 1), part = Math.min(1, rise);
    const i = Math.min(this.NT - 2, Math.floor(x)), j = Math.min(this.MT - 2, Math.floor(y)), fx = x - i, fy = y - j, T = this.T, a = (j * this.NT + i) * 3, b = a + this.NT * 3;
    for (let c = 0; c < 3; c++) o[c] = part * ((T[a + c] * (1 - fx) + T[a + 3 + c] * fx) * (1 - fy) + (T[b + c] * (1 - fx) + T[b + 3 + c] * fx) * fy);
    return o;
  }

  multiTable() {                                                   // light scattered many times, by the height of the sun and of the place
    const out = new Float32Array(MULTI * LEVELS.length * 3), N = 32;
    LEVELS.forEach((h, j) => {
      for (let i = 0; i < MULTI; i++) {
        const muS = (i / (MULTI - 1) * 2 - 1) ** 3, sunDir = [Math.sqrt(1 - muS * muS), muS, 0], L = [0, 0, 0], f = [0, 0, 0];
        for (let k = 0; k < N; k++) {
          const y = 1 - 2 * (k + 0.5) / N, s = Math.sqrt(1 - y * y), a = k * 2.399963, dir = [s * Math.cos(a), y, s * Math.sin(a)];
          const q = this.march(dir, sunDir, 10, h + 0.01, true);
          for (let c = 0; c < 3; c++) { L[c] += q.L[c] / N; f[c] += q.f[c] / N; }
        }
        for (let c = 0; c < 3; c++) out[(j * MULTI + i) * 3 + c] = L[c] / (1 - f[c]);
      }
    });
    return out;
  }

  multiAt(muS, h, o) {
    const x = (Math.cbrt(muS) * 0.5 + 0.5) * (MULTI - 1), i = Math.min(MULTI - 2, Math.max(0, Math.floor(x))), fx = x - i, m = this.multi;
    let j = 0; while (j < LEVELS.length - 2 && h > LEVELS[j + 1]) j++;
    const fy = Math.min(1, Math.max(0, (h - LEVELS[j]) / (LEVELS[j + 1] - LEVELS[j]))), a = (j * MULTI + i) * 3, b = a + MULTI * 3;
    for (let c = 0; c < 3; c++) o[c] = (m[a + c] * (1 - fx) + m[a + 3 + c] * fx) * (1 - fy) + (m[b + c] * (1 - fx) + m[b + 3 + c] * fx) * fy;
    return o;
  }

  // Light arriving from direction dir. height: of the observer in km.  L: all but M; M: light scattered once by haze, still without its phase
  march(dir, sun, steps, height, forTable = false) {
    const r0 = R + height, mu = dir[1], [dist, ground] = exitDistance(r0, mu);
    const cosS = dir[0] * sun[0] + dir[1] * sun[1] + dir[2] * sun[2];
    const pr = 3 / (16 * Math.PI) * (1 + cosS * cosS), iso = 1 / (4 * Math.PI), L = [0, 0, 0], M = [0, 0, 0], T = [1, 1, 1], f = [0, 0, 0], many = [0, 0, 0];
    let tPrev = 0;
    for (let k = 0; k < steps; k++) {
      const t1 = dist * ((k + 1) / steps) ** 2, t = (tPrev + t1) / 2, dt = t1 - tPrev; tPrev = t1;
      const x = dir[0] * t, y = r0 + dir[1] * t, z = dir[2] * t, r = hypot(x, y, z), [p, m, o] = densities(Math.max(0, r - R));
      const muS = (x * sun[0] + y * sun[1] + z * sun[2]) / r, Ts = this.transmittance(r, muS), ms = forTable ? null : this.multiAt(muS, r - R, many);
      for (let c = 0; c < 3; c++) {
        const sr = RAY[c] * p, sm = this.mieS[c] * m, ext = sr + sm + this.mieA[c] * m + OZ[c] * o, e = Math.exp(-ext * dt);
        const S = forTable ? Ts[c] * (sr + sm) * iso : Ts[c] * sr * pr + ms[c] * (sr + sm), way = T[c] * (1 - e) / ext;
        L[c] += S * way;
        if (forTable) f[c] += (sr + sm) * way; else M[c] += Ts[c] * sm * way;
        T[c] *= e;
      }
    }
    if (ground) {                                                  // sunlight thrown back by the ground
      const y = r0 + dir[1] * dist, x = dir[0] * dist, z = dir[2] * dist, r = hypot(x, y, z), muS = (x * sun[0] + y * sun[1] + z * sun[2]) / r;
      if (muS > 0) { const Ts = this.transmittance(R + 0.001, muS); for (let c = 0; c < 3; c++) L[c] += T[c] * Ts[c] * muS * 0.25 / Math.PI; }
    }
    for (let c = 0; c < 3; c++) { L[c] *= SUN[c]; M[c] *= SUN[c]; }
    return { L, M, T, f };
  }

  sunColor(elevation, height = 0.15) {                             // direct sunlight at the ground, also when the sun is just setting
    const w = 0.27 * Math.PI / 180, out = [0, 0, 0];
    for (const o of [-0.6, 0, 0.6]) { const T = this.transmittance(R + height, Math.sin(elevation + o * w)); for (let c = 0; c < 3; c++) out[c] += T[c] * SUN[c] / 3; }
    return out;
  }

  // Two maps of the sky, one above the other, each W x H: azimuth from the sun 0..pi across, elevation from -90 to 90 degrees with more
  // rows near the horizon.  Below L, above M (see march).  Returns RGBA floats and the irradiance of the upper half as spherical harmonics
  // (in the frame where the sun stands at azimuth 0 = +x); what the ground throws back is added where the ground is known.
  sky(elevation, W = 64, H = 64, height = 0.15) {
    const sun = [Math.cos(elevation), Math.sin(elevation), 0], map = new Float32Array(W * H * 8), sh = Array.from({ length: 9 }, () => [0, 0, 0]), gold = golden(elevation);
    for (let j = 0; j < H; j++) {
      const v = (j + 0.5) / H * 2 - 1, el = Math.sign(v) * v * v * Math.PI / 2, y = Math.sin(el), c = Math.cos(el);
      const dEl = Math.PI / 2 * 2 * Math.abs(v) * 2 / H;           // width of the row in elevation
      for (let i = 0; i < W; i++) {
        const az = (i + 0.5) / W * Math.PI, dir = [c * Math.cos(az), y, c * Math.sin(az)], { L, M } = this.march(dir, sun, 24, height);
        vivid(L); vivid(M); for (let k = 0; k < 3; k++) M[k] *= gold[k];
        map.set([L[0], L[1], L[2], 1], (j * W + i) * 4); map.set([M[0], M[1], M[2], 1], ((H + j) * W + i) * 4);
        const dw = dEl * c * (Math.PI / W), p = hazePhase(dir[0] * sun[0] + y * sun[1]), all = L.map((v, k) => v + M[k] * p);
        if (y > 0) for (const s of [1, -1]) addSH(sh, dir[0], dir[1], dir[2] * s, all, dw);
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

// Position of the sun over Budapest, lifted by the bending of light in the air.  Civil time (CET, CEST in summer).
export function sunPosition(day, hour, lat = 47.4979, lon = 19.0402) {
  const summer = day >= 88 && day < 299 ? 1 : 0, utc = hour - 1 - summer, g = 2 * Math.PI / 365 * (day - 1 + (utc - 12) / 24);
  const eq = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const dec = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const ha = ((utc * 60 + eq + 4 * lon) / 4 - 180) * Math.PI / 180, la = lat * Math.PI / 180;
  const sinEl = Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(ha);
  const low = Math.asin(sinEl) * 180 / Math.PI, bend = low > -4 ? 1.02 / 60 / Math.tan((low + 10.3 / (low + 5.11)) * Math.PI / 180) * Math.min(1, (low + 4) / 3) : 0;   // degrees, Saemundsson's formula
  const el = (low + bend) * Math.PI / 180, az = Math.atan2(-Math.sin(ha) * Math.cos(dec), Math.sin(dec) * Math.cos(la) - Math.cos(dec) * Math.cos(ha) * Math.sin(la));
  return { elevation: el, azimuth: az, dir: [Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)] };   // azimuth from north, clockwise
}
