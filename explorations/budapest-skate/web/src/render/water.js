// Surface of the Danube and of ponds: small waves as a sum of moving sines.  Waves shorter than two pixels turn into roughness, so that the river does not glitter from afar.
export const WATER = (() => {
  const waves = [[0.9, 0.55, 23, 1.0], [-0.5, 1.0, 13.5, 1.1], [1.0, -0.25, 8.1, 1.2], [0.2, 1.0, 5.3, 1.25], [-0.9, 0.5, 3.4, 1.2], [0.7, 0.75, 2.1, 1.15], [-0.3, 1.0, 1.31, 1.1], [1.0, 0.35, 0.83, 1.0], [-0.75, -0.6, 0.49, 0.9], [0.45, -0.9, 0.29, 0.8]];
  const line = ([x, y, l, s], i) => { const n = Math.hypot(x, y), k = 2 * Math.PI / l, w = Math.sqrt(9.81 * k * (1 + (0.017 / l) ** 2));      // deep water: speed by length
    return `  wave(q + warp * ${(l * 0.35).toFixed(3)}, vec2(${(x / n).toFixed(4)}, ${(y / n).toFixed(4)}), ${k.toFixed(4)}, ${w.toFixed(3)}, ${(i * 2.399).toFixed(3)}, ${s.toFixed(2)}, px, slope, lost);`; };
  return `
void wave(vec2 p, vec2 dir, float k, float w, float phase, float s, float px, inout vec2 slope, inout float lost) {
  float seen = saturate(1.6 - px * k * 0.45); slope += dir * (cos(dot(p, dir) * k - uCam.w * w + phase) * s * seen); lost += s * s * 0.5 * (1.0 - seen * seen);
}
void water(inout Surface s, vec2 p, float px) {                    // p: place in the world in metres; px: size of a pixel on the water
  vec2 q = p - vec2(-0.15, 0.9) * uCam.w, slope = vec2(0.0); float lost = 0.0;                            // the river flows south with about one metre per second
  float patch0 = vnoise(q / 46.0) * 0.6 + vnoise(q / 13.0 + 7.0) * 0.4;                                                 // smooth and rough patches, as eddies make them
  vec2 warp = vec2(vnoise(q / 9.0), vnoise(q / 9.0 + 31.0)) * 2.0 - 1.0;
${waves.map(line).join('\n')}
  float rms = (0.010 + 0.055 * uWeather.w * uWeather.w + 0.012 * uWeather.x) * (0.45 + 1.1 * patch0) * (1.0 - 0.5 * saturate(px * 0.15)); slope *= rms; lost *= rms * rms;
  s.normal = normalize(vec3(-slope.x, 1.0, -slope.y)); s.rough = clamp(sqrt(sqrt(lost * 2.0 + 1e-5)), 0.05, 0.5); s.albedo = vec3(0.040, 0.047, 0.036); s.model = MODEL_WATER; s.metal = 0.0; s.ao = 1.0;
}
`; })();
