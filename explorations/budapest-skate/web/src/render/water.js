// Surface of the Danube and of ponds: small waves as a sum of moving sines.  Waves shorter than two pixels turn into roughness, so that the river does not glitter from afar.
// Steepness: the mean square slope of wind waves is 0.003 + 0.005 for each m/s of wind (Cox and Munk 1954); most of it belongs to the short waves, which on a river are nearly all there is.
const STEEP = [0.036, 0.085];                                      // rms slope of one wave in calm air, and what a storm adds: together the ten waves make 2.2 times as much
const RIPPLES = 0.0006;                                            // mean square slope of the ripples that are too small even beside the eye
const BODY = 'vec3(0.075, 0.071, 0.038)';                          // light that comes back out of the water itself: brown silt.  Median of the river on 27 photographs: from above 120,126,122 on the screen, from the banks 113,120,126
export const WATER = (() => {
  // direction east and south, length in metres, share of the steepness.  Long waves are sines; short ones are noise that runs along, for sines of many directions look like woven cloth.
  const waves = [[0.9, 0.55, 23, 0.25], [-0.5, 1.0, 13.5, 0.35], [1.0, -0.25, 8.1, 0.5], [0.2, 1.0, 5.3, 0.7], [-0.9, 0.5, 3.4, 0.9], [0.7, 0.75, 2.1, 1.1], [-0.3, 1.0, 1.31, 1.25], [1.0, 0.35, 0.83, 1.3], [-0.75, -0.6, 0.49, 1.3], [0.45, -0.9, 0.29, 1.25]];
  const SHORT = 4, CREST = 1.7;                                    // metres up to which a wave is noise; how much longer its crest is than the wave
  const GRADIENT = 1.58;                                           // makes the slopes of the noise as steep as those of a sine (rms, computed for this CREST)
  const line = ([x, y, l, s], i) => { const n = Math.hypot(x, y), k = 2 * Math.PI / l, w = Math.sqrt(9.81 * k * (1 + (0.017 / l) ** 2));      // deep water: speed by length
    return `  ${l > SHORT ? 'wave' : 'chop'}(q + warp * ${(l * 0.35).toFixed(3)}, vec2(${(x / n).toFixed(4)}, ${(y / n).toFixed(4)}), ${k.toFixed(4)}, ${w.toFixed(3)}, ${(i * 2.399).toFixed(3)}, ${s.toFixed(2)}, px, slope, lost);`; };
  return `
float shown(float px, float k) { return saturate(1.6 - px * k * 0.45); }                            // share of a wave that pixels of this size can show; the rest becomes roughness
void wave(vec2 p, vec2 dir, float k, float w, float phase, float s, float px, inout vec2 slope, inout float lost) {
  float seen = shown(px, k); slope += dir * (cos(dot(p, dir) * k - uCam.w * w + phase) * s * seen); lost += s * s * 0.5 * (1.0 - seen * seen);
}
void chop(vec2 p, vec2 dir, float k, float w, float phase, float s, float px, inout vec2 slope, inout float lost) {
  float seen = shown(px, k); lost += s * s * 0.5 * (1.0 - seen * seen); if (seen <= 0.0) return;
  vec2 u = vec2(dot(p, dir) - uCam.w * w / k, dot(p, vec2(-dir.y, dir.x)) * ${(1 / CREST).toFixed(3)}) * (k / PI) + phase * vec2(15.5, 4.9), i = floor(u), f = u - i, d = 6.0 * f * (1.0 - f); f = f * f * (3.0 - 2.0 * f);
  float a = hash12(i), b = hash12(i + vec2(1, 0)), c = hash12(i + vec2(0, 1)), e = hash12(i + vec2(1, 1));
  vec2 g = d * vec2(mix(b - a, e - c, f.y), mix(c - a, e - b, f.x) * ${(1 / CREST).toFixed(3)}) * (s * seen * ${GRADIENT}); slope += dir * g.x + vec2(-dir.y, dir.x) * g.y;
}
void water(inout Surface s, vec2 p, float px) {                    // p: place in the world in metres; px: size of a pixel on the water
  vec2 q = p - vec2(-0.15, 0.9) * uCam.w, slope = vec2(0.0); float lost = 0.0;                            // the river flows south with about one metre per second
  float patch0 = vnoise(q / 46.0) * 0.6 + vnoise(q / 13.0 + 7.0) * 0.4;                                                 // smooth and rough patches, as eddies make them
  vec2 warp = vec2(vnoise(q / 9.0), vnoise(q / 9.0 + 31.0)) * 2.0 - 1.0;
${waves.map(line).join('\n')}
  float rms = (${STEEP[0]} + ${STEEP[1]} * uWeather.w) * (0.45 + 1.1 * patch0); slope *= rms; lost = lost * rms * rms + ${RIPPLES};
  s.normal = normalize(vec3(-slope.x, 1.0, -slope.y)); s.rough = clamp(sqrt(sqrt(lost)), 0.05, 0.5); s.albedo = ${BODY}; s.model = MODEL_WATER; s.metal = 0.0; s.ao = 1.0;
}
`; })();

// For the light pass: the wave that a pixel shows in this frame.  Waves smaller than a pixel are picked at random among those that the eye can see; at a flat angle these are the ones that lean
// towards it.  So the river mirrors the sky well above the horizon and only a third to a half of its light, not like a pane of glass, and lamps on the far bank get long reflections.
export const FACET = `
vec3 facet(vec3 n, vec3 v, float rough, vec2 r) {
  float reach = max(length(v.xz), 1e-3), rise = v.y / reach, spread = rough * rough * 0.7071; vec2 e = v.xz / reach, tilt = n.xz / max(n.y, 0.1), t = vec2(dot(tilt, e), dot(tilt, vec2(-e.y, e.x)));   // towards the eye, across
  float a = spread * sqrt(-2.0 * log(1.0 - 0.999 * r.x)); vec2 z = a * vec2(cos(r.y * 2.0 * PI), sin(r.y * 2.0 * PI));
  t += vec2(mix(a, z.x, smoothstep(0.3, 2.0, rise / max(spread, 1e-3))), z.y); t.x = max(abs(rise + t.x), 0.02) - rise;      // what would lean away from the eye is hidden by the wave before it
  return normalize(vec3(e.x * t.x - e.y * t.y, 1.0, e.y * t.x + e.x * t.y));
}
// Two numbers for the choice of a facet: every pixel starts somewhere else, and its frames then fill the square evenly (Roberts' R2 sequence).  Interleaved noise drew fine diagonal lines on the river.
vec2 pick(vec2 px, float frame) { return fract(hash22(px) + frame * vec2(0.7548777, 0.5698403)); }
#define FACETS 4
// What the waves of a pixel mirror, all together: the mean over FACETS of them, one for each quarter of the waves by steepness, leaning to four sides.  The sky is so smooth that this is as good as
// hundreds of random ones, and nothing is left to flicker.  sky: its light times the share that is mirrored.  bank: share that comes from close above the horizon, where houses stand, and its direction.
struct Mirror { vec3 sky, bank; float share, low; };
Mirror inWaves(vec3 n, vec3 v, float rough) {
  Mirror w = Mirror(vec3(0.0), vec3(0.0), 0.0, 0.0); float k = 1.0 / float(FACETS);
  for (int i = 0; i < FACETS; i++) {
    vec3 m = facet(n, v, rough, vec2((float(i) + 0.5) * k, 0.12 + 0.381966 * float(i))), r = reflect(-v, m); r.y = abs(r.y) + 0.004;
    float f = k * (0.02 + 0.98 * pow(1.0 - saturate(dot(m, v)), 5.0)), low = f * (1.0 - 0.8 * smoothstep(0.05, 0.3, r.y));
    w.sky += (f - low) * skyAt(r, max(0.10, 0.45 * rough)); w.share += f; w.low += low; w.bank += low * r;
  }
  w.bank = normalize(w.bank); return w;
}
`;
