// Vertex array of the roofs of a region, made in the region worker.
// 16 bytes for each corner: x, z (i16, 2 cm) | y (cm), house (u16) | normal (i8 x, z), kind, material (u8) | highest and lowest point of the face (u16, cm)
export const ROOF_STRIDE = 16;

// Roof corners of a region file (rv of pipeline/pack_buildings.py, 6 numbers each) with the height of the ridge and of the eave of their face added.
export function roofMesh(rv) {
  const n = rv.length / 6, src = new Uint16Array(rv.buffer, rv.byteOffset, rv.length), out = new Uint16Array(n * 8), faces = new Map(), key = (o) => (src[o + 4] * 65536 + src[o + 3]) * 8 + (src[o + 5] & 7);     // house, normal, kind
  for (let i = 0; i < n; i++) { const o = i * 6, k = key(o), y = src[o + 2], f = faces.get(k); if (!f) faces.set(k, [y, y]); else { f[0] = Math.max(f[0], y); f[1] = Math.min(f[1], y); } }
  for (let i = 0; i < n; i++) { const o = i * 6, q = i * 8; for (let c = 0; c < 6; c++) out[q + c] = src[o + c]; [out[q + 6], out[q + 7]] = faces.get(key(o)); }
  return out.buffer;
}
