// Rows of a texture of whole numbers, handed out to parts that come and go, like the regions of the city.
// The texture has no more rows than are needed: when there is no room it becomes larger, and everything in it is written again.
export class Rows {
  constructor(gpu, { format, width, rows }) { Object.assign(this, { gpu, format, width, rows: 0, free: [], held: new Map() }); this.grow(rows); }

  grow(more) {
    const { gpu } = this, had = this.rows; if (this.tex) gpu.free(this.tex); this.rows += more;
    this.tex = gpu.texture({ format: this.format, w: this.width, h: this.rows, filter: gpu.gl.NEAREST }); this.give(had, more); for (const [row, data] of this.held) this.write(row, data);
  }

  give(row, n) {                                                   // free rows next to each other become one place
    this.free.push([row, n]); this.free.sort((a, b) => a[0] - b[0]);
    for (let i = this.free.length - 1; i > 0; i--) if (this.free[i - 1][0] + this.free[i - 1][1] === this.free[i][0]) { this.free[i - 1][1] += this.free[i][1]; this.free.splice(i, 1); }
  }

  write(row, data) { const { gl } = this.gpu; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, row, this.width, data.length / 4 / this.width, gl.RGBA_INTEGER, gl.UNSIGNED_INT, data); }

  // data: Uint32Array with four numbers for each texel; -> the row at which it stands
  add(data) {
    const n = Math.ceil(data.length / 4 / this.width), place = () => this.free.find((f) => f[1] >= n); let f = place(); if (!f) { this.grow(Math.max(n, this.rows)); f = place(); }
    const row = f[0], full = new Uint32Array(n * this.width * 4); full.set(data); f[0] += n; f[1] -= n; if (!f[1]) this.free.splice(this.free.indexOf(f), 1);
    this.held.set(row, full); this.write(row, full); return row;
  }

  remove(row) { const n = this.held.get(row).length / 4 / this.width; this.held.delete(row); this.give(row, n); }
}
