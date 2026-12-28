// "About this device": a closed line at the end of the settings with what the game found out about the machine it runs on.  A player who has trouble can send a picture of it.
import { h, text } from './dom.js';

const mb = (bytes) => `${Math.round(bytes / 1e6)} MB`, KNOWN = { bc: 'packed as BC7 and BC5', etc: 'packed as ETC2 and EAC' };

// -> [[name, value], ...]
export function facts(g) {
  const { gpu, renderer: r } = g, { control: c, q } = r, s = gpu.stats, has = ['multi', 'timer', 'aniso', 'clip'].filter((k) => gpu.ext[k]).map((k) => ({ multi: 'many draws at once', timer: 'timer', aniso: 'sharp at a slant', clip: 'fine depth' }[k]));
  return [
    ['Chip', gpu.renderer], ['Quality', `${r.tier}${g.settings.get('quality') === 'auto' ? ', chosen by the game' : ''}`],
    ['Picture', `${r.w} × ${r.h} drawn, ${r.W} × ${r.H} finished, ${Math.round(innerWidth * devicePixelRatio)} × ${Math.round(innerHeight * devicePixelRatio)} on the screen`],
    ['Its sizes', `${c.pictures.map((mp, i) => (i === c.size ? `[${mp}]` : mp)).join(', ')} million points`],
    ['Speed', c.pace ? `${Math.round(1000 / c.pace)} pictures a second` : 'not measured yet'],
    ['Memory', `textures ${mb(s.textures)}, shapes ${mb(s.buffers)}${q.memory < Infinity ? `, together at most ${q.memory} MB` : ''}`],
    ['Textures', KNOWN[gpu.family] ?? gpu.packing ?? 'not packed yet'], ['The chip can', [...has, gpu.firstCorner && 'first corner'].filter(Boolean).join(', ') || 'nothing special'],
    ['Steps down', `${g.settings.get('thrift')} of 2, after the browser took the picture away`], ['Browser', navigator.userAgent],
  ];
}

// { el, update }: update writes the numbers anew as long as the line is open
export function about(g) {
  const cells = facts(g).map(([name, value]) => [name, h('dd', {}, value)]), el = h('details', { class: 'about' }, h('summary', {}, 'About this device'), h('dl', {}, ...cells.flatMap(([name, dd]) => [h('dt', {}, name), dd])));
  return { el, update() { if (el.open) facts(g).forEach(([, value], i) => text(cells[i][1], value)); } };
}
