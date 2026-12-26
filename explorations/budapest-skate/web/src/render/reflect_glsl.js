// Shader code of the reflections; see reflect.js.
export const REFLECT = `
uniform samplerCube tProbe; uniform sampler2D tLast; uniform vec4 uReflect;       // on or off for the march, steps, 1 = the last picture is valid, levels of the probe
vec4 marched(vec3 rel, vec3 n, vec3 r, float noise) {              // colour and how sure it is
  vec4 a = uVP * vec4(rel + n * 0.02 + r * 0.02, 1.0), b = uVP * vec4(r, 0.0);
  float far = 1500.0; if (b.w < 0.0) far = min(far, (a.w - 0.3) / -b.w); if (far < 0.05) return vec4(0.0);
  vec4 e = a + b * far; vec2 p0 = a.xy / a.w, p1 = e.xy / e.w, d = p1 - p0;                       // from here on in the picture, -1..1
  vec2 room = (sign(d) - p0) / (d + vec2(equal(d, vec2(0.0))) * 1e-6); float stop = min(1.0, min(room.x, room.y)); if (stop <= 0.0) return vec4(0.0);
  float w0 = 1.0 / a.w, w1 = 1.0 / e.w, steps = uReflect.y, before = 0.0, zb = a.w; vec2 half2 = 0.5 * uScale.xy;
  for (float i = 1.0; i <= steps; i++) {
    float t = pow((i - 1.0 + noise) / steps, 1.7) * stop; vec2 q = p0 + d * t; float zr = 1.0 / mix(w0, w1, t), ds = textureLod(tDepth, q * half2 + half2, 0.0).r, zs = viewZ(ds);
    if (zr > zs * 1.0005 + 0.01) {
      vec3 way = relPos(q * 0.5 + 0.5, ds) - rel;                  // a ray that rises cannot meet the level water it came from: far away one pixel holds many metres of it, and half of the rays ended there
      if (zr - zs < abs(zr - zb) * 1.6 + 0.12 + 0.012 * zs && (r.y <= 0.0 || way.y > 0.3 * r.y * length(way))) {      // the ray went into the surface, not behind something thin
        float lo = before, hi = t; for (int k = 0; k < 5; k++) { float m = (lo + hi) * 0.5; float z = viewZ(textureLod(tDepth, (p0 + d * m) * half2 + half2, 0.0).r); if (1.0 / mix(w0, w1, m) > z) hi = m; else lo = m; }
        q = p0 + d * hi; float dep = textureLod(tDepth, q * half2 + half2, 0.0).r; if (dep == SKY_DEPTH) return vec4(0.0);
        vec4 last = uVPPrev * vec4(relPos(q * 0.5 + 0.5, dep), 1.0); vec2 uv = last.xy / last.w * 0.5 + 0.5, rim = min(uv, 1.0 - uv);
        return vec4(min(kept(textureLod(tLast, uv, 0.0).rgb), vec3(24.0)), smoothstep(0.0, 0.06, min(rim.x, rim.y)));
      }
    }
    before = t; zb = zr;
  }
  return vec4(0.0);
}
vec3 skyline(vec3 r, float rough, float sky) {                     // sky above, street and houses below
  vec3 low = (skyIrradiance(vec3(0, 1, 0)) * sky + uSunCol.rgb * max(uSunDir.y, 0.0) * 0.45 * sky) * 0.22; float h = mix(0.75, 0.02, smoothstep(0.1, 0.9, sky));
  return mix(low, skyAt(r, rough), smoothstep(h - 0.12 - 0.4 * rough, h + 0.06 + 0.4 * rough, r.y));
}
vec3 environment(vec3 rel, float dist, vec3 n, vec3 r, float rough, float sky, float noise) {
  float near = 1.0 - smoothstep(60.0, 260.0, dist); vec3 c = skyline(r, rough, sky);
  if (near > 0.0) c = mix(c, textureLod(tProbe, r, rough * uReflect.w).rgb, near);
  float use = uReflect.x * uReflect.z * (1.0 - smoothstep(0.22, 0.36, rough)) * near;
  if (use > 0.0) { vec4 m = marched(rel, n, r, noise); c = mix(c, m.rgb, m.a * use); }
  return c;
}
// The river: sky (light that the waves mirror, see skyInWaves) and what stands around it.  r: direction of one wave picked at random, f: the share that this one mirrors, share: that of all, mid: middle of all directions.
vec3 riverMirror(vec3 rel, float dist, vec3 n, vec3 sky, vec3 mid, float share, vec3 r, float f, float rough, float noise) {
  vec3 c = mix(textureLod(tProbe, mid, rough * uReflect.w).rgb * share, sky, smoothstep(0.05, 0.3, mid.y) * 0.8); float use = uReflect.x * uReflect.z;
  r = normalize(mix(r, mid, 0.8 * smoothstep(200.0, 800.0, dist)));                          // far away one wave picked at random is only grain
  if (use > 0.0) { vec4 m = marched(rel, n, r, noise); c = mix(c, m.rgb * f, m.a * use); }
  return c;
}
`;
