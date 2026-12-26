// White water at the piers of the Danube bridges: a wave before each pier and two torn lines of foam behind it, drawn by the light pass on water only.
export const PIERS_NEAR = 8;                                       // so many piers at once: those next to the camera
const FLOW = 1.3;                                                  // metres in a second, the usual speed of the river in the city

// Measured on the models of the bridges at the level of the water: middle x and z, half the width across the river, half the length along it, direction of the flow (radians, 0 = south, + = to the east)
const ANGLE = { arpad: -0.342, chain: 0.275, margaret: 0.033, margaretPest: -0.475, liberty: 0.651, north: -0.394, petofi: 0.621, rakoczi: -0.035 };
const line = (angle, wide, long, ...p) => p.map(([x, z]) => [x, z, wide, long, ANGLE[angle]]);
export const PIERS = [
  ...line('arpad', 3.4, 18.9, [543.7, -4574.4], [724.7, -4510.5], [821.8, -4476.2], [919.0, -4441.9], [995.8, -4413.4], [1080.7, -4383.4], [1152.8, -4359.4], [1249.0, -4325.4], [1320.7, -4300.1]),
  ...line('chain', 7.6, 16.7, [162.7, -92.2], [357.5, -147.7]),
  ...line('liberty', 3.3, 13.8, [1038.5, 1406.7], [1178.1, 1300.3]),
  ...line('margaret', 4.7, 19.5, [59.6, -1864.8], [148.3, -1867.7]), ...line('margaretPest', 4.7, 19.5, [337.6, -1825.2], [416.4, -1784.7]),
  ...line('north', 2.4, 6.6, [1846.2, -7332.3], [1932.2, -7297.0], [2018.2, -7261.6], [2104.2, -7226.2], [2190.2, -7190.8], [2276.2, -7155.4], [2663.1, -6995.9], [2725.0, -6970.2]),
  ...line('petofi', 3.9, 16.1, [1681.8, 2168.4], [1807.8, 2078.2]),
  ...line('rakoczi', 2.3, 7.8, [1851.0, 3226.3], [1949.5, 3229.4], [2048.0, 3232.5], [2146.4, 3235.6], [2244.9, 3238.7]),
  ...line('rakoczi', 3.6, 17.3, [1849.2, 3256.1], [1947.7, 3259.7], [2046.2, 3263.3], [2144.6, 3266.9], [2243.1, 3270.5])];

const MOVED = 25;                                                  // metres after which the nearest are sought again
const at = new Float32Array(PIERS_NEAR * 4), flow = new Float32Array(PIERS_NEAR * 2), from = [1e9, 1e9];
// Puts the nearest piers into the uniforms of the light pass.
export function setPiers(gl, u, [cx, , cz]) {
  if (Math.hypot(cx - from[0], cz - from[1]) > MOVED) {
    from[0] = cx; from[1] = cz; const far = ([x, z]) => (x - cx) ** 2 + (z - cz) ** 2;
    [...PIERS].sort((a, b) => far(a) - far(b)).slice(0, PIERS_NEAR).forEach(([x, z, w, l, a], i) => { at.set([x, z, w, l], i * 4); flow.set([Math.sin(a), Math.cos(a)], i * 2); });
  }
  gl.uniform4fv(u.uPiers, at); gl.uniform2fv(u.uPierFlow, flow);
}

export const FOAM = `
uniform vec4 uPiers[${PIERS_NEAR}]; uniform vec2 uPierFlow[${PIERS_NEAR}];
float foam(vec2 p, float dist) {                                   // share of white water
  float most = 0.0; vec2 way = vec2(0.0);
  for (int i = 0; i < ${PIERS_NEAR}; i++) {
    vec4 k = uPiers[i]; vec2 d = p - k.xy, f = uPierFlow[i]; float along = dot(d, f), side = abs(dot(d, vec2(f.y, -f.x))); if (along < -k.w - 5.0 || along > k.w + 90.0 || side > k.z + 14.0) continue;
    float behind = max(along + k.w, 0.0), edge = k.z + 0.5 + 0.05 * behind, wide = 0.7 + 0.045 * behind;                      // the lines start at the nose, drift apart and grow wider
    float lines = exp(-sq((side - edge) / wide)) * exp(-behind / 38.0) * step(-k.w, along), nose = exp(-sq((length(vec2(side, max(-k.w + k.z - along, 0.0))) - k.z - 0.4) / 0.9)) * smoothstep(-k.w + k.z + 1.0, -k.w, along);
    float wake = 0.35 * smoothstep(edge + 1.0, edge - 2.0, side) * smoothstep(k.w - 1.0, k.w + 3.0, along) * exp(-(along - k.w) / 22.0), here = max(max(lines, nose), wake);
    if (here > most) { most = here; way = f; }
  }
  if (most < 0.02) return 0.0;
  vec2 q = p - way * uCam.w * ${FLOW.toFixed(2)}; float torn = vnoise(q * 0.9) * 0.45 + vnoise(q * 2.7 + 5.0) * 0.35 + vnoise(q * 8.0) * 0.20;                       // foam comes in patches that go down the river
  return smoothstep(0.62, 0.30, torn / (0.35 + most) - 0.25 * smoothstep(60.0, 400.0, dist)) * most * 0.75;
}
`;
