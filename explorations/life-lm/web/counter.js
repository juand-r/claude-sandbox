/* The counter of one unit, simulated cell by cell (Conway's Game of Life, B3/S23) for the viewer page.

   The data (counter.json, from src/demo_export.py) hold the six semi-Snark stages of the machine's counter in
   both states, the input glider, an eater for the overflow glider, and a probe box on the overflow lane.
   The grid is the box `box`; after every generation, cells within `margin` of its edge are deleted. Cells
   outside the box can never be born (their neighbours are outside or in the cleared margin), so this equals
   an unbounded Life step followed by the deletion, which is what demo_export.py checks with our dense stepper.
   tests/demo_check.js runs this file under node against those checks.

   Works in a browser (global LifeCounter) and in node (module.exports). */
(function (root) {
  'use strict';

  function LifeCounter(data) {
    const [x0, y0, x1, y1] = data.box;
    const W = x1 - x0, H = y1 - y0, M = data.margin;
    let grid = new Uint8Array(W * H), next = new Uint8Array(W * H);
    const idx = (x, y) => (y - y0) * W + (x - x0);
    const toIdx = cells => cells.map(([x, y]) => idx(x, y));
    const stages = data.stages.map(([s0, s1]) => {
      const a = new Set(toIdx(s0)), b = new Set(toIdx(s1));
      return { s0: toIdx(s0), s1: toIdx(s1), on0: [...a].filter(i => !b.has(i)), on1: [...b].filter(i => !a.has(i)) };
    });
    const eater = toIdx(data.eater), glider = toIdx(data.glider);
    const [px0, py0, px1, py1] = data.probe;
    const self = { W, H, x0, y0, generation: 0, injected: 0, overflows: 0 };
    let quiet = data.quiet;

    self.reset = function (preset) {
      grid.fill(0);
      stages.forEach((s, m) => ((preset >> m) & 1 ? s.s1 : s.s0).forEach(i => { grid[i] = 1; }));
      eater.forEach(i => { grid[i] = 1; });
      self.generation = 0; self.injected = 0; self.overflows = 0; quiet = data.quiet;
    };

    self.inject = function () {
      glider.forEach(i => { grid[i] = 1; });
      self.injected += 1;
    };

    self.step = function () {
      for (let y = 0; y < H; y++) {
        const up = y > 0 ? (y - 1) * W : -1, row = y * W, dn = y < H - 1 ? (y + 1) * W : -1;
        for (let x = 0; x < W; x++) {
          let n = 0;
          const l = x > 0, r = x < W - 1;
          if (up >= 0) { if (l) n += grid[up + x - 1]; n += grid[up + x]; if (r) n += grid[up + x + 1]; }
          if (l) n += grid[row + x - 1];
          if (r) n += grid[row + x + 1];
          if (dn >= 0) { if (l) n += grid[dn + x - 1]; n += grid[dn + x]; if (r) n += grid[dn + x + 1]; }
          next[row + x] = n === 3 || (n === 2 && grid[row + x]) ? 1 : 0;
        }
      }
      for (let y = 0; y < H; y++) {
        for (let x = 0; x < W; x++) {
          if (x < M || x >= W - M || y < M || y >= H - M) next[y * W + x] = 0;
        }
      }
      [grid, next] = [next, grid];
      self.generation += 1;
      let hit = false;
      for (let y = py0; y < py1 && !hit; y++) for (let x = px0; x < px1; x++) if (grid[idx(x, y)]) { hit = true; break; }
      if (hit && quiet >= data.quiet) self.overflows += 1;
      quiet = hit ? 0 : quiet + 1;
    };

    /* Per stage, 0 or 1 when its cells match that state, null while it is changing. Stage 0 first. */
    self.bits = () => stages.map(s => {
      if (s.on0.every(i => grid[i]) && !s.on1.some(i => grid[i])) return 0;
      if (s.on1.every(i => grid[i]) && !s.on0.some(i => grid[i])) return 1;
      return null;
    });

    self.value = function () {
      const b = self.bits();
      return b.includes(null) ? null : b.reduce((v, bit, m) => v + (bit << m), 0);
    };

    self.alive = i => grid[i] === 1;
    self.isStatic = new Uint8Array(W * H);
    stages.forEach(s => s.s0.concat(s.s1).forEach(i => { self.isStatic[i] = 1; }));
    eater.forEach(i => { self.isStatic[i] = 1; });

    self.cells = function () {
      const out = [];
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (grid[y * W + x]) out.push([x + x0, y + y0]);
      return out;
    };

    self.clone = function () {
      const c = LifeCounter(data);
      c.load(grid, self.generation, self.injected, self.overflows, quiet);
      return c;
    };
    self.load = function (g, gen, inj, ov, q) { grid.set(g); self.generation = gen; self.injected = inj; self.overflows = ov; quiet = q; };

    self.reset(0);
    return self;
  }

  if (typeof module === 'object' && module.exports) module.exports = LifeCounter;
  else root.LifeCounter = LifeCounter;
})(this);
