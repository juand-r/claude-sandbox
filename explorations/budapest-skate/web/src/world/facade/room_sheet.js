// The textures behind the windows of the shops: the table of their rooms, there from the start, and the sheet with the pictures of all things, which comes after the first view.  Until then the rooms are empty.
import { Compressor } from '../../core/compress.js';
import { getFile } from '../../core/net.js';
import { COARSEST, plan } from './furnish.js';
import { SAMPLERS } from './layout.js';
import { CLOSED } from './outfits.js';
import { TRADE } from './trades.js';

const SIZE = { low: 'low', medium: 'high', high: 'high', ultra: 'high' };         // which of the two sheets, by quality: 1.4 and 4 MB on the graphics chip
const DIR = './data/rooms/', OLD = 64;                             // a trade in its old-fashioned form is written as its number + OLD

// ?trade=bar,old_restaurant (tools/facade.mjs --trade): all shops of the city become some of these, to look at rooms without looking for a shop of the kind.
export function shopDefines(g) {
  if (!g.options.trade) return {};
  const list = g.options.trade.split(',').map((t) => { const old = t.startsWith('old_'), k = TRADE[old ? t.slice(4) : t]; if (k === undefined) throw new Error(`There is no trade "${t}"; the list is in trades.js`); return k + (old ? OLD : 0); });
  return { SHOW_TRADES: `int[${list.length}](${list})` };
}

export class Rooms {                                               // belongs to the city, which binds both textures for its shaders
  init(gpu) {
    const { gl } = gpu; this.gpu = gpu; this.sheet = gpu.texture({ format: gl.RGBA8, w: 1, h: 1, filter: gl.NEAREST }); this.furnish(null, 'low');          // one texel: the shader knows from it that the sheet is not here yet
  }

  furnish(things, size) {
    const { gpu } = this, { gl } = gpu, { w, h, data } = plan(things, size, CLOSED); if (this.plan) gpu.free(this.plan);
    this.plan = gpu.texture({ format: gl.RGBA16F, w, h, filter: gl.NEAREST, bytes: 8 }); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.plan.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RGBA, gl.FLOAT, data);
  }

  hang(sheet, things, size) { this.gpu.free(this.sheet); this.sheet = sheet; this.furnish(things, size); }
  bind() { this.gpu.bind(SAMPLERS.tRooms, this.sheet); this.gpu.bind(SAMPLERS.tPlan, this.plan); }
}

export class RoomSheet {
  name = 'roomSheet'; late = 1; done = false;

  async init(g) {
    this.size = SIZE[g.renderer.tier];
    [this.head, this.picture] = await Promise.all([getFile(DIR + 'things.json', (r) => r.json()), getFile(`${DIR}${this.size}.webp`, async (r) => createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))]);
    this.packed = Compressor.prepare(g);
  }

  ready(g) {
    const { gpu } = g, { gl } = gpu, { width: w, height: h } = this.picture, raw = gpu.texture({ format: gl.SRGB8_ALPHA8, w, h, levels: COARSEST + 1, filter: gl.LINEAR_MIPMAP_LINEAR });
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, raw.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, this.picture); gl.generateMipmap(gl.TEXTURE_2D); this.picture.close();
    g.city.rooms.hang(this.packed ? Compressor.whole(gpu, 'bc7', raw) : raw, this.head.things, this.size); this.picture = this.head = null; this.done = true;
  }
}
