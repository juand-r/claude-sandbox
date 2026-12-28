// Shapes of the town map as the graphics chip wants them: areas cut into triangles, lines cut into straight pieces.  Plain arithmetic on the layers of map_data.js (tests/map_shapes.test.mjs).
//
//   families(layer)              which ring lies in which: [[outer ring, hole, hole ...], ...].  The file does not say it, because its areas are filled by the even-odd rule
//   packets(list, points, most)  neighbours of a list tied together, so that each bundle is made within a few milliseconds and can be left out when it is not in the picture
//   triangles(layer, families)   Int16Array with x, z of three corners for each triangle
//   pieces(layer, lines, closed) {data, count}: PIECE bytes for each straight piece of these lines
//   strokes(hills, steep)        the same for the strokes on the hills that have this steepness (0 .. 2)
//   once(layer)                  the lines of a layer of rings without what two rings share: a border between two districts is one line, not two
//
// PIECE: x, z of both ends (Int16, metres), direction of the cut at both ends (Int8 pairs), metres from the beginning of the line (Float32).  Two pieces that follow each other share
// their corner; each of them draws only its side of the cut, so that a line that lets the ground through has the same strength everywhere.  0, 0: no neighbour there, the end is round.
export const PIECE = 16;
const CELL = 512, SIDE = 128, OFF = 32768;                         // grid for the question "which rings lie over this place": metres per cell, cells per side, shift to positive numbers
const SHARP = 0.35;                                                // where a line turns back almost into itself (length of the sum of both directions) there is no useful cut
export const THIN = 45;                                            // strokes are left out by "every 3rd, 5th, 9th": all of these divide 45

// ---- which ring lies in which ----
const wide = (box, i) => (box[4 * i + 2] - box[4 * i]) * (box[4 * i + 3] - box[4 * i + 1]);
function inside(l, i, px, pz) {                                    // even-odd rule for one ring
  const { x, z, start } = l; let odd = false;
  for (let k = start[i], e = start[i + 1], j = e - 1; k < e; j = k++) if ((z[k] > pz) !== (z[j] > pz) && px < (x[j] - x[k]) * (pz - z[k]) / (z[j] - z[k]) + x[k]) odd = !odd;
  return odd;
}

// Three places on ring i decide, because one of them may lie exactly on the other ring.
function holds(l, j, i) {
  const { x, z, start } = l, a = start[i], n = start[i + 1] - a; let yes = 0;
  for (let q = 0; q < 3; q++) { const k = a + Math.floor(q * n / 3), m = a + (Math.floor(q * n / 3) + 1) % n; yes += inside(l, j, (x[k] + x[m]) / 2, (z[k] + z[m]) / 2); }
  return yes > 1;
}

export function families(l) {
  const { count, x, z, start, box } = l, grid = new Map(), cell = (v) => v + OFF >> 9, own = new Map(), hole = [];
  for (let i = 0; i < count; i++) for (let j = cell(box[4 * i + 1]); j <= cell(box[4 * i + 3]); j++) for (let k = cell(box[4 * i]); k <= cell(box[4 * i + 2]); k++) { const c = j * SIDE + k; if (grid.has(c)) grid.get(c).push(i); else grid.set(c, [i]); }
  for (let i = 0; i < count; i++) {
    let deep = 0, around = -1; const size = wide(box, i);
    for (const j of grid.get(cell(z[start[i]]) * SIDE + cell(x[start[i]]))) {
      if (j === i || box[4 * j] > box[4 * i] || box[4 * j + 1] > box[4 * i + 1] || box[4 * j + 2] < box[4 * i + 2] || box[4 * j + 3] < box[4 * i + 3] || wide(box, j) <= size || !holds(l, j, i)) continue;
      deep++; if (around < 0 || wide(box, j) < wide(box, around)) around = j;
    }
    if (deep % 2) hole.push([around, i]); else own.set(i, [i]);    // an island in a lake in a park is an area again
  }
  for (const [o, i] of hole) { if (!own.has(o)) throw new Error(`Ring ${i} of the map is a hole in a hole`); own.get(o).push(i); }
  return [...own.values()];
}

export function packets(list, points, most) {
  const out = []; let n = 0, now = null;
  for (const e of list) { const p = points(e); if (!now || n + p > most) { now = []; n = 0; out.push(now); } now.push(e); n += p; }
  return out;
}

// ---- areas ----
// Cuts one ear after the other off a polygon.  Holes are first joined to the outside by a cut to a corner that they can see.
// A polygon is a loop of nodes: V the number of its point, N and P the nodes after and before it, B its place in the list of corners that turn the other way (-1: not in it).
let V = new Int32Array(1024), N = new Int32Array(1024), P = new Int32Array(1024), B = new Int32Array(1024), size = 0;
function node(v) {
  if (size === V.length) [V, N, P, B] = [V, N, P, B].map((a) => { const b = new Int32Array(a.length * 2); b.set(a); return b; });
  V[size] = v; N[size] = P[size] = size; B[size] = -1; return size++;
}
const link = (a, b) => { N[a] = b; P[b] = a; };
const cross = (x, z, a, b, c) => (x[b] - x[a]) * (z[c] - z[a]) - (x[c] - x[a]) * (z[b] - z[a]);

function loop(l, i, turn) {                                        // the ring i as nodes that turn left (turn = 1) or right (-1); points that say nothing new are left out
  const { x, z, start } = l, a = start[i], n = start[i + 1] - a; let area = 0; for (let k = 0, j = n - 1; k < n; j = k++) area += x[a + j] * z[a + k] - x[a + k] * z[a + j];
  const way = area * turn > 0 ? 1 : -1; let first = -1, last = -1;
  for (let k = 0; k < n; k++) { const v = way > 0 ? a + k : a + n - 1 - k; if (last >= 0 && x[V[last]] === x[v] && z[V[last]] === z[v]) continue; const q = node(v); if (last < 0) first = q; else link(last, q); last = q; }
  if (last !== first && x[V[last]] === x[V[first]] && z[V[last]] === z[V[first]]) last = P[last]; link(last, first); return first;
}

// Does the way from the corner n to the point m begin inside the polygon?
function opens(x, z, n, m) {
  const a = V[P[n]], b = V[n], c = V[N[n]], left = cross(x, z, a, b, m) > 0, right = cross(x, z, b, c, m) > 0;
  return cross(x, z, a, b, c) > 0 ? left && right : left || right;
}

// Joins the hole that contains the node m, its easternmost corner, to the polygon of head: the first edge to the east is looked up, then the corner of it that m can see.
function join(l, head, m) {
  const { x, z } = l, mx = x[V[m]], mz = z[V[m]]; let near = Infinity, p = -1, n = head;
  do {
    const a = V[n], b = V[N[n]];
    if (z[a] <= mz && z[b] >= mz && z[a] !== z[b]) { const at = x[a] + (mz - z[a]) / (z[b] - z[a]) * (x[b] - x[a]); if (at >= mx && at < near) { near = at; p = z[a] === mz ? n : z[b] === mz ? N[n] : x[a] > x[b] ? n : N[n]; } }
    n = N[n];
  } while (n !== head);
  if (p < 0) throw new Error(`A hole of the map lies outside its area, at ${mx}, ${mz}`);
  // corners between m and that place hide the corner; the one closest to the direction east is seen
  const px = x[V[p]], pz = z[V[p]], turn = pz < mz ? -1 : 1, tan = (q) => Math.abs(z[V[q]] - mz) / (x[V[q]] - mx); let best = Infinity, seen = p; n = head;
  do {
    const v = V[n], qx = x[v], qz = z[v];
    if (qx > mx && qx <= Math.max(px, near) && turn * (qz - mz) >= 0 && turn * ((qx - mx) * (pz - mz) - (px - mx) * (qz - mz)) >= 0 && turn * ((px - near) * (qz - mz) - (qx - near) * (pz - mz)) >= 0 && opens(x, z, n, V[m])) {
      const t = tan(n); if (t < best || t === best && qx < x[V[seen]]) { best = t; seen = n; }
    }
    n = N[n];
  } while (n !== head);
  const after = N[seen], before = P[m], m2 = node(V[m]), s2 = node(V[seen]); link(seen, m); link(before, m2); link(m2, s2); link(s2, after);
}

function clip(l, head, out, o) {
  const { x, z } = l, bent = []; let left = 0, n = head;
  const sort = (q, turned) => {                                    // puts a node into the list or takes it out
    if (turned === B[q] >= 0) return; if (turned) { B[q] = bent.length; bent.push(q); return; }
    const last = bent.pop(); if (last !== q) { bent[B[q]] = last; B[last] = B[q]; } B[q] = -1;
  }, turned = (q) => cross(x, z, V[P[q]], V[q], V[N[q]]) < 0;
  do { left++; sort(n, turned(n)); n = N[n]; } while (n !== head);
  // an ear holds no other corner of the polygon; only those that turn the other way can lie in it
  const free = (a, b, c) => {
    const ax = x[a], az = z[a], bx = x[b], bz = z[b], cx = x[c], cz = z[c];
    for (let i = 0; i < bent.length; i++) { const v = V[bent[i]], qx = x[v], qz = z[v]; if ((bx - ax) * (qz - az) - (qx - ax) * (bz - az) >= 0 && (cx - bx) * (qz - bz) - (qx - bx) * (cz - bz) >= 0 && (ax - cx) * (qz - cz) - (qx - cx) * (az - cz) >= 0 && !(qx === ax && qz === az || qx === bx && qz === bz || qx === cx && qz === cz)) return false; }
    return true;
  };
  for (let idle = 0; left > 2;) {                                  // idle: corners tried since the last ear.  Rounded coordinates may let a ring touch itself: then the next corner is cut that turns the right way
    const a = P[n], c = N[n], t = cross(x, z, V[a], V[n], V[c]);
    if (t !== 0 && (t < 0 || idle <= left && !free(V[a], V[n], V[c]))) { if (++idle > 2 * left) break; n = c; continue; }
    if (t > 0) for (const v of [V[a], V[n], V[c]]) { out[o++] = x[v]; out[o++] = z[v]; }
    link(a, c); sort(n, false); sort(a, turned(a)); sort(c, turned(c)); left--; idle = 0; n = N[c];
  }
  return o;
}

export function triangles(l, groups) {
  let most = 0; for (const f of groups) { for (const i of f) most += l.start[i + 1] - l.start[i] + 2; } const out = new Int16Array(6 * most); let o = 0;
  for (const [ring, ...holes] of groups) {
    size = 0; const head = loop(l, ring, 1), east = holes.map((i) => { let n = loop(l, i, -1), m = n; const first = n; do { if (l.x[V[n]] > l.x[V[m]]) m = n; n = N[n]; } while (n !== first); return m; });
    for (const m of east.sort((a, b) => l.x[V[b]] - l.x[V[a]])) join(l, head, m);
    o = clip(l, head, out, o);
  }
  return out.slice(0, o);
}

// ---- lines ----
export function pieces(l, lines, closed = false) {
  const { x, z, start } = l; let most = 0; for (const i of lines) most += start[i + 1] - start[i];
  const data = new ArrayBuffer(most * PIECE), ends = new Int16Array(data), cuts = new Int8Array(data), way = new Float32Array(data), at = []; let o = 0;
  for (const i of lines) {
    at.length = 0; for (let k = start[i]; k < start[i + 1]; k++) if (!at.length || x[k] !== x[at.at(-1)] || z[k] !== z[at.at(-1)]) at.push(k);
    if (closed && at.length > 1 && x[at[0]] === x[at.at(-1)] && z[at[0]] === z[at.at(-1)]) at.pop();
    const n = at.length, last = closed ? n : n - 1, first = o; let gone = 0; if (n < 2) continue;
    for (let k = 0; k < last; k++, o++) {
      const a = at[k], b = at[(k + 1) % n], e = o * PIECE / 2; ends[e] = x[a]; ends[e + 1] = z[a]; ends[e + 2] = x[b]; ends[e + 3] = z[b]; way[o * 4 + 3] = gone; gone += Math.hypot(x[b] - x[a], z[b] - z[a]);
      if (k) cut(ends, cuts, o - 1, o);
    }
    if (closed && n > 2) cut(ends, cuts, o - 1, first);
  }
  return { data: new Uint8Array(data, 0, o * PIECE), count: o };
}

// The cut at the corner between the pieces a and b: a line through the corner, given by the direction in which one crosses it.
function cut(ends, cuts, a, b) {
  const dir = (o) => { const e = o * PIECE / 2, dx = ends[e + 2] - ends[e], dz = ends[e + 3] - ends[e + 1], l = Math.hypot(dx, dz); return [dx / l, dz / l]; }, [ax, az] = dir(a), [bx, bz] = dir(b), sx = ax + bx, sz = az + bz, l = Math.hypot(sx, sz); if (l < SHARP) return;
  cuts[a * PIECE + 10] = cuts[b * PIECE + 8] = Math.round(sx / l * 127); cuts[a * PIECE + 11] = cuts[b * PIECE + 9] = Math.round(sz / l * 127);
}

export function strokes(h, steep) {
  let n = 0; for (let i = 0; i < h.count; i++) n += h.steep[i] === steep; const data = new ArrayBuffer(n * PIECE), ends = new Int16Array(data), way = new Float32Array(data); let o = 0;
  for (let i = 0; i < h.count; i++) if (h.steep[i] === steep) {
    const e = o * PIECE / 2, x = h.x[2 * i], z = h.x[2 * i + 1]; ends[e] = x; ends[e + 1] = z; ends[e + 2] = x + h.d[i]; ends[e + 3] = z + h.d[h.count + i];
    way[o++ * 4 + 3] = ((i - steep) % THIN + THIN) % THIN;         // instead of the metres: the number that decides whether it is left out
  }
  return { data: new Uint8Array(data), count: n };
}

export function once(l) {
  const x = [], z = [], start = [0], seen = new Set(), key = (a, b) => { const p = `${l.x[a]},${l.z[a]}`, q = `${l.x[b]},${l.z[b]}`; return p < q ? p + ' ' + q : q + ' ' + p; }, end = () => { if (x.length > start.at(-1)) start.push(x.length); };
  for (let i = 0; i < l.count; i++) {
    for (let k = l.start[i]; k < l.start[i + 1]; k++) {
      const n = k + 1 < l.start[i + 1] ? k + 1 : l.start[i], e = key(k, n); if (l.x[k] === l.x[n] && l.z[k] === l.z[n]) continue; if (seen.has(e)) { end(); continue; }
      seen.add(e); if (x.length === start.at(-1)) { x.push(l.x[k]); z.push(l.z[k]); } x.push(l.x[n]); z.push(l.z[n]);
    }
    end();
  }
  const box = []; for (let i = 0; i + 1 < start.length; i++) { const xs = x.slice(start[i], start[i + 1]), zs = z.slice(start[i], start[i + 1]); box.push(Math.min(...xs), Math.min(...zs), Math.max(...xs), Math.max(...zs)); }
  return { count: start.length - 1, start, x, z, box };
}

export const boxOf = (l, lines) => { const b = [Infinity, Infinity, -Infinity, -Infinity]; for (const i of lines) for (let k = 0; k < 4; k++) b[k] = Math[k < 2 ? 'min' : 'max'](b[k], l.box[4 * i + k]); return b; };
