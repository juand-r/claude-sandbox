// Where there is no paint yet, a map is a drawing: paler and almost without colour.  Used by the small map and by the tiles of the large one.
import { h } from './dom.js';

const FADED = 0.66, PALE = 0.4;                                    // how much of the colour goes (water must stay water), how much white lies over the rest
export const colour = (paint) => Math.min(1, Math.max(0, (paint - 0.3) / 0.4));       // the edge of the paint lies at 0.5 (game/paint.js)

export class Unpainted {
  constructor(grid) {                                              // samples of the paint across a picture
    const canvas = () => h('canvas', { width: grid, height: grid }); this.grid = grid; this.mask = canvas(); this.lead = canvas();
    this.m = this.mask.getContext('2d', { willReadFrequently: true }); this.l = this.lead.getContext('2d'); this.bits = this.m.createImageData(grid, grid);
  }

  // Over the picture in c, a square of `size` pixels whose upper left corner lies at (x0, z0) in the world and which is `metres` wide.
  lay(c, size, paint, x0, z0, metres) {
    const { grid, bits, mask, lead, m, l } = this, step = metres / grid;
    for (let j = 0, k = 3; j < grid; j++) for (let i = 0; i < grid; i++, k += 4) bits.data[k] = 255 * (1 - colour(paint.at(x0 + (i + 0.5) * step, z0 + (j + 0.5) * step)));
    m.putImageData(bits, 0, 0); l.globalCompositeOperation = 'copy'; l.drawImage(mask, 0, 0); l.globalCompositeOperation = 'source-in'; l.fillStyle = '#f7f5f0'; l.fillRect(0, 0, grid, grid);
    c.globalCompositeOperation = 'saturation'; c.globalAlpha = FADED; c.drawImage(mask, 0, 0, size, size); c.globalCompositeOperation = 'source-over'; c.globalAlpha = PALE; c.drawImage(lead, 0, 0, size, size); c.globalAlpha = 1;
  }
}
