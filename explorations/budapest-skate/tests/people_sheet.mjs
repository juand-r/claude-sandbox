// Pictures of people on a bare stage; needs no data of the city.
//   node tests/people_sheet.mjs outdir scene ... [--size 960x540] [--hour 15] [--weather clear] [--tier high] [--frames 6]
// Scenes: summer winter faces moves sitting lawn reactions far animals birds things hats packs bags near near_cold
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const HERE = path.dirname(fileURLToPath(import.meta.url)), PAGE_LIMIT = 1500000;              // ms: on a full machine one waits long for the page
process.env.DATA_DIR = path.join(HERE, 'people_stage');            // before the server module is loaded
const { open, args } = await import('../tools/shot.mjs');
const { _: [out, ...asked], size = '960x540', hour = 15, weather = 'clear', tier = 'high', frames = 6 } = args(process.argv.slice(2));
const row = (n, f, step = 0.95) => Array.from({ length: n }, (_, i) => ({ x: (i - (n - 1) / 2) * step, yaw: 180, ...f(i) })), who = (i) => ['man', 'woman', 'man', 'woman', 'child', 'woman', 'man', 'woman'][i % 8], CLIPS = ['walk', 'walk_phone', 'walk_bag', 'walk_talk', 'stand', 'stand_phone', 'talk', 'listen'];
const crowd = (temp) => [...row(8, (i) => ({ who: who(i), temp, seed: i * 13 + 5, clip: i % 3 ? 'stand' : 'walk', t: 0.15 + i * 0.1 })), ...row(9, (i) => ({ who: who(i + 1), temp, seed: i * 17 + 105, z: -1.9, clip: CLIPS[i % 8], t: i * 0.13, yaw: 180 + (i - 4) * 12 }), 1.05)];
const SCENES = {
  summer: { cast: crowd(27), day: 190 }, winter: { cast: crowd(1), day: 15 }, spring: { cast: crowd(15), day: 105 },
  faces: { cast: row(6, (i) => ({ who: who(i), temp: 24, seed: i * 31 + 3, yaw: 180 + (i % 3 - 1) * 22 }), 0.5), at: [0, 101.55, 1.9], look: [0, -2], fov: 45, day: 190 },
  moves: { cast: [...row(8, (i) => ({ who: 'man', seed: 5, temp: 27, t: i / 8, clip: 'walk', yaw: 90 }), 1.1), ...row(8, (i) => ({ who: 'woman', seed: 9, temp: 27, t: i / 8, clip: 'walk', yaw: 90, z: -2 }), 1.2)], day: 190 },
  sitting: { cast: row(8, (i) => ({ who: who(i), temp: 22, seed: i + 50, clip: ['sit', 'sit_phone', 'sit_cup', 'sit_talk'][i % 4], t: 0.25, yaw: i < 4 ? 180 : 120 })), day: 190 },
  lawn: { cast: row(8, (i) => ({ who: who(i), temp: 25, seed: i + 90, clip: i % 2 ? 'lawn_back' : 'lawn', t: 0.25, yaw: i < 4 ? 180 : 110 }), 1.0), at: [0, 101.4, 4.2], look: [0, -14], day: 190 },
  reactions: { cast: row(8, (i) => ({ who: who(i), temp: 22, seed: i + 70, clip: ['cheer', 'clap', 'stagger', 'stagger', 'back', 'back', 'back', 'cheer'][i], t: [0.2, 0.1, 0.3, 0.6, 0.2, 0.35, 0.6, 0.5][i], yaw: 160 }), 1.1), day: 190 },
  things: { cast: [{ who: 'woman', clip: 'walk_pram', more: 'pram' }, { who: 'man', clip: 'walk_umbrella', more: 'umbrella', temp: 9 }, { who: 'woman', clip: 'stand_umbrella', more: 'umbrella', temp: 9 }, { who: 'man', clip: 'walk_case', more: 'suitcase' }, { who: 'woman', clip: 'walk_bag', more: 'tote' }, { who: 'man', clip: 'walk_leash' }].map((c, i) => ({ x: (i - 2.5) * 1.25, yaw: 130, t: 0.1, seed: i + 90, temp: 18, ...c })), day: 105 },
  animals: { cast: row(8, (i) => ({ who: i % 3 === 2 ? 'terrier' : 'dog', seed: i + 3, clip: ['walk', 'stand', 'sniff', 'walk'][i % 4], t: 0.2, yaw: 100 + i * 20 }), 0.8), at: [0, 101, 3], look: [0, -12], day: 190 },
  birds: { cast: row(12, (i) => ({ who: ['pigeon', 'crow', 'gull'][i % 3], bird: i % 2 || i > 8 ? 'fly' : 'sit', clip: i % 2 || i > 8 ? (i % 4 === 1 ? 'fly' : 'glide') : ['peck', 'walk', 'look'][i % 3], t: 0.22, seed: i, yaw: 110 + i * 25 }), 0.42), at: [0, 100.9, 2.1], look: [0, -18], day: 190 },
  hats: { cast: [...row(9, (i) => ({ who: 'man', temp: 0, seed: 5, clip: 'stand', yaw: 205, wear: ['head_' + ['short', 'parted', 'bald'][i % 3], 'top_coat', 'bottom_straight', ['beanie', 'cap', 'flat_cap', 'felt_hat', 'beanie', 'cap', 'flat_cap', 'felt_hat', 'beanie'][i]] }), 0.55), ...row(8, (i) => ({ who: i < 6 ? 'woman' : 'child', temp: 0, seed: 9, z: 1.2, yaw: 160, wear: ['head_' + ['long', 'bob', 'long', 'bob', 'tail', 'bun', 'short', 'tail'][i], i < 6 ? 'top_puffer_long' : 'top_puffer', i < 6 ? 'bottom_boots' : 'bottom_jeans', i < 2 ? 'beanie' : i > 5 || i < 4 ? 'bobble' : 'scarf'] }), 0.5)], at: [0, 101.65, 3.7], look: [0, -6], fov: 50, day: 15 },
  packs: { cast: row(8, (i) => ({ who: ['man', 'woman', 'child', 'man', 'woman', 'man', 'woman', 'man'][i], temp: [27, 27, 27, 27, 27, 27, 2, 2][i], seed: 7, clip: 'stand', yaw: i % 2 ? 150 : 200, wear: [['head_short', 'top_tee', 'bottom_shorts', 'backpack'], ['head_long', 'top_tank', 'bottom_shorts', 'backpack'], ['head_short', 'top_tee', 'bottom_shorts', 'backpack'], ['head_short', 'top_rolled', 'bottom_jeans', 'backpack'], ['head_bob', 'top_tee', 'bottom_slim', 'backpack'], ['head_parted', 'top_jumper', 'bottom_jeans', 'backpack'], ['head_long', 'top_puffer', 'bottom_slim', 'backpack'], ['head_short', 'top_coat', 'bottom_jeans', 'backpack']][i] }), 0.62), at: [0, 101.35, 2.9], look: [0, -4], fov: 55, day: 190 },
  bags: { cast: row(8, (i) => ({ who: 'woman', temp: i < 4 ? 26 : 3, seed: 7, clip: i % 2 ? 'walk' : 'stand', t: 0.2, yaw: [90, 20, 250, 180][i % 4], wear: ['head_bob', ['top_tee', 'top_tee', 'top_dress', 'top_jumper', 'top_coat', 'top_coat', 'top_puffer', 'top_puffer'][i], ...(i === 2 ? [] : ['bottom_slim']), 'shoulder_bag'] }), 0.62), at: [0, 101.35, 2.9], look: [0, -8], fov: 62, day: 190 },
  // two people at 2 m from the camera, three at 4 m, five at 8 m, as one meets them in a street
  near: { cast: [2, 4, 8].flatMap((d, r) => Array.from({ length: [2, 3, 5][r] }, (_, i, n = [2, 3, 5][r]) => ({ who: who(i + r), temp: 23, seed: i * 19 + r * 41 + 11, x: (i - (n - 1) / 2) * [1.15, 1.35, 1.5][r] + r * 0.12, z: -d, clip: CLIPS[(i * 3 + r) % 8], t: 0.12 + i * 0.29, yaw: 180 + ((i * 5 + r) % 3 - 1) * 38 }))), at: [0, 101.6, 0], look: [0, -9], fov: 62, day: 190 },
  near_cold: { cast: [2, 4, 8].flatMap((d, r) => Array.from({ length: [2, 3, 5][r] }, (_, i, n = [2, 3, 5][r]) => ({ who: who(i + r), temp: 8, seed: i * 19 + r * 41 + 11, x: (i - (n - 1) / 2) * [1.15, 1.35, 1.5][r] + r * 0.12, z: -d, clip: CLIPS[(i * 3 + r) % 8], t: 0.12 + i * 0.29, yaw: 180 + ((i * 5 + r) % 3 - 1) * 38 }))), at: [0, 101.6, 0], look: [0, -9], fov: 62, day: 300 },
  far: { cast: Array.from({ length: 40 }, (_, i) => ({ who: who(i), temp: 24, seed: i + 200, x: (i % 5 - 2) * 1.5 + (i % 3) * 0.3, z: -10 - Math.floor(i / 5) * 6, clip: 'walk', t: i * 0.37, yaw: i % 2 ? 180 : 0 })), at: [0, 101.6, 2], fov: 40, day: 190 },
};
if (!out || asked.some((s) => !SCENES[s])) throw new Error('usage: node tests/people_sheet.mjs outdir ' + Object.keys(SCENES).join('|'));

const g = await open({ size, tier, page: 'data/stage.html', timeout: PAGE_LIMIT, quiet: true });
try {
  for (const name of asked.length ? asked : Object.keys(SCENES)) {
    const { picture, stats } = await g.page.evaluate(async ([s, hour, weather, frames]) => {
      game.cast.set(s.cast); const stats = await game.pose({ at: s.at ?? [0, 101.5, 5.6], look: s.look ?? [0, -5], fov: s.fov ?? 50, hour, weather, frames, day: s.day });
      return { stats, picture: game.picture() };
    }, [SCENES[name], +hour, weather, +frames]);
    fs.writeFileSync(path.join(out, name + '.png'), Buffer.from(picture.split(',')[1], 'base64')); console.log(name, JSON.stringify(stats));
  }
} finally { await g.close(); }
if (g.errors.length) throw new Error(g.errors.join('\n'));
