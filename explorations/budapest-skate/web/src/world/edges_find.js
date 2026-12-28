// Finds the lines one can slide on in the triangles of a city tile or of a landmark.

const FLAT = 0.72;                                                 // steepest line that is taken: rise over its length
const SHARP = Math.cos(22 * Math.PI / 180);                        // two faces that meet at less than this angle make no edge
const MIN = 0.25;                                                  // metres

// The upper corners of kerbs and quays, the tops of walls (eaves, garden walls) and the ridges and hips of roofs.
// Generators here give way now and then, so that the work can be spread over several frames; the last value is the list of edges.
export function* fromTile(region, tile, classes) {
  const { ground, walls, roofs } = region.solid, cx = region.center[0], cz = region.center[1], out = [];
  if (ground) kerbs(ground, tile, classes, cx, cz, out); yield;
  if (walls) tops(walls, tile, cx, cz, out); yield;
  if (roofs) out.push(...yield* convex(corners(roofs, tile, cx, cz), 'roof'));
  return out;
}

// A kerb is a vertical face between two levels of the ground.  Its corners carry their height above the lower side: more than 0 is the upper edge.
function kerbs(m, tile, classes, cx, cz, out) {
  const S = new Int16Array(m.vb), U = new Uint16Array(m.vb), words = m.stride / 2, ib = m.ib, [first, count, base = 0] = m.tiles[tile], kerb = classes.kerb, quay = classes.quay;
  const point = (v) => [S[v] * 0.02 + cx, U[v + 2] * 0.01, S[v + 1] * 0.02 + cz];
  for (let i = first; i < first + count; i += 3) {
    const a = (ib[i] + base) * words, cls = U[a + 4] & 255; if (cls !== kerb && cls !== quay) continue;
    const b = (ib[i + 1] + base) * words, c = (ib[i + 2] + base) * words, ha = U[a + 5] > 0, hb = U[b + 5] > 0, hc = U[c + 5] > 0;
    if (ha + hb + hc !== 2) continue;                              // the other triangle of the face has the lower edge
    push(out, point(ha ? a : b), point(hc ? c : b), cls === quay ? 'quay' : 'kerb');
  }
}

function tops(m, tile, cx, cz, out) {                              // 4 corners for each wall, the last two are the upper ones; 6 indices
  const S = new Int16Array(m.vb), U = new Uint16Array(m.vb), words = m.stride / 2, ib = m.ib, [first, count, base = 0] = m.tiles[tile];
  for (let i = first; i < first + count; i += 6) {
    const v = (ib[i] + base) * words, p = v + 2 * words, q = v + 3 * words;
    if (U[p + 2] - U[v + 2] < 40) continue;                        // lower than 40 cm: rounding between two houses
    push(out, [S[q] * 0.02 + cx, U[q + 2] * 0.01, S[q + 1] * 0.02 + cz], [S[p] * 0.02 + cx, U[p + 2] * 0.01, S[p + 1] * 0.02 + cz], 'roof');
  }
}

function corners(m, tile, cx, cz) {
  const S = new Int16Array(m.vb), U = new Uint16Array(m.vb), words = m.stride / 2, ib = m.ib, [first, count, base = 0] = m.tiles[tile], tri = new Float64Array(count * 3);
  for (let i = 0; i < count; i++) { const v = (ib[first + i] + base) * words; tri[i * 3] = S[v] * 0.02 + cx; tri[i * 3 + 1] = U[v + 2] * 0.01; tri[i * 3 + 2] = S[v + 1] * 0.02 + cz; }
  return tri;
}

export function fromTriangles(tri) { return convex(tri, 'ledge'); }

// Edges where two triangles meet and the surface falls away on both sides, at least one of them a surface to stand on.
function* convex(tri, kind) {
  const n = tri.length / 9, half = new Map(), out = [], N = new Float64Array(n * 3);
  const key = (o) => Math.round(tri[o] * 50) * 1048583 + Math.round(tri[o + 1] * 50) * 7919 + Math.round(tri[o + 2] * 50) * 2097169;
  for (let i = 0; i < n; i++) {
    const o = i * 9, ux = tri[o + 3] - tri[o], uy = tri[o + 4] - tri[o + 1], uz = tri[o + 5] - tri[o + 2], vx = tri[o + 6] - tri[o], vy = tri[o + 7] - tri[o + 1], vz = tri[o + 8] - tri[o + 2];
    const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx, l = Math.hypot(x, y, z); if (l < 1e-6) continue;
    N[i * 3] = x / l; N[i * 3 + 1] = y / l; N[i * 3 + 2] = z / l;
    const k = [key(o), key(o + 3), key(o + 6)];
    for (let e = 0; e < 3; e++) {
      const p = k[e], q = k[(e + 1) % 3]; if (p === q) continue;
      const id = p < q ? `${p},${q}` : `${q},${p}`, other = half.get(id);
      if (other === undefined) { half.set(id, i * 3 + e); continue; }
      const j = Math.floor(other / 3) * 3, far = i * 9 + ((e + 2) % 3) * 3, a = i * 9 + e * 3, b = i * 9 + ((e + 1) % 3) * 3;
      const cos = N[j] * N[i * 3] + N[j + 1] * N[i * 3 + 1] + N[j + 2] * N[i * 3 + 2]; if (cos > SHARP) continue;
      const below = N[j] * (tri[far] - tri[a]) + N[j + 1] * (tri[far + 1] - tri[a + 1]) + N[j + 2] * (tri[far + 2] - tri[a + 2]); if (below > -1e-3) continue;      // a valley
      if (Math.max(N[j + 1], N[i * 3 + 1]) < 0.35) continue;       // the corner of a house, the underside of a beam
      push(out, [tri[a], tri[a + 1], tri[a + 2]], [tri[b], tri[b + 1], tri[b + 2]], kind);
    }
    if (i % 64 === 63) yield;
  }
  return out;
}

function push(out, a, b, kind) {
  const l = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
  if (l < (kind === 'kerb' || kind === 'quay' ? 0.02 : MIN) || Math.abs(b[1] - a[1]) > FLAT * l) return;
  out.push({ a, b, kind });
}
