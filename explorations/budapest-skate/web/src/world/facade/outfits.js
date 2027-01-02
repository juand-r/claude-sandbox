// How the shops of today are furnished: for each trade of trades.js its hours and a few rooms, of which each shop takes one by chance.  Another time needs another one of these files (docs/ERAS.md).
//   hours   opens, closes (26: two in the morning), hours by which shops differ, share of the shops that let a shutter down when they are closed.  Guessed from what is usual in Budapest.
//   now     rooms of today; old: rooms of an étkezde, a söröző, a presszó, for shops with the mark "old" (pipeline/pack_shops.py)
// A room, in metres from the glass and above the floor:
//   deep     the back wall; rows: the two rows of furniture; panel: [height, colour] of a wooden panelling; floor: [kind, colour, colour of the joints or of the other tiles]
//   light    [colour, strength] of the lamps; hang: how high they hang (0 or less: below the ceiling); even: share of the light that is the same everywhere; after: share that stays on after closing
//   walls 3, a 4, b 3, ink 3: colours, of which a shop takes one each.  Paints of the furniture: a upholstery and accents, b wood, c cloth; ink: letters on the glass
//   upper    [height, colour] of the walls above that height; window: [from, to] of the window as shares of the opening, the rest is the door (else the left 62 %); fall: how fast daylight fades inwards (else 0.7 per metre); day: how many times more of it (rooms with windows on two sides)
//   inOrder  true: the things stand in the order of their lists, the first in the first cell seen from the street on the left, and not by chance (a room that somebody has looked up)
//   film     how dense a foil in colour a covers the whole glass; lowTo: up to here the glass has what stands in "low", or a curtain ("cloth" with chequers in colour a, or "lace"); topFrom: from here on what stands in "top" (both above the pavement)
// and what stands there, [width of a cell, height of its feet, share of the cells that have something, how far it may stand off their middle or 'fill', four things in turn (null: nothing)]:
//   low, top, sheet, door, pull   on the glass (door: at eye height, pull: at the handle); front: the display; near, far: the rows; lamps: above the first row; back: at the walls
// The things are drawn by pipeline/rooms/ (list: web/data/rooms/things.json).
const WARM = '#ffcb95', SOFT = '#ffddb8', WHITE = '#fff3e4', COLD = '#e8f1ff';
const GOLD = ['#d9b45b', '#f2efe6', '#e8dcc0'], PALE = ['#f2efe6', '#f2efe6', '#d8dde0'], RED = ['#b9302b', '#f2efe6', '#2f4a8c'];

export const CLOSED = {                                            // what one sees instead of the people when nobody is there
  guests_cloth: 'table_cloth', guests_cafe: 'table_cafe', guests_etkezde: 'table_chequer', guests_kadar: 'table_kadar', bar_man: 'bar_front', haircut: 'chair_barber', desk_clerk: 'desk',
  waiter: null, assistant: null, customer_woman: null, customer_man: null, white_coat: null, card_open: null, led_open: null,
};

const hours = { door: [2, 1.45, 0.75, 0.3, 'hours', 'card_open', 'hours', 'hours'], pull: [2, 0.92, 0.6, 0.6, 'stickers'] };
const menu = { ...hours, sheet: [1.3, 1.18, 0.6, 1, 'menu', 'menu', 'menu_day'] };
const letters = (what, ...more) => ({ topFrom: 1.86, top: [1.3, 2.0, 0.6, 0, what, ...more] });
const lamps = (thing, cell, hang) => ({ lamps: [cell, 0, 1, 0, thing], hang });
const boards = ['boards', '#6a4527'], dark = ['boards', '#3d291b'], tiles = ['tiles', '#a89f90', '#6f685e'], chequers = ['chequers', '#c9c1b0', '#6d3a2c'], pale = ['tiles', '#c3c0b8', '#8f8c86'];

const etkezde = {
  deep: 4.4, rows: [1.35, 2.9], light: [WARM, 0.95], even: 0.5, panel: [1.15, '#6b472b'], c: '#ece7da', walls: ['#d8c79a', '#c9cda6', '#dcc7ab'], a: ['#b3242a', '#a82430', '#2f4f96', '#2f6b45'], b: ['#5b3a22', '#6d4526', '#3f2a1b'],
  ...menu, sheet: [1.3, 1.25, 0.9, 1, 'menu_day', 'menu', 'menu_day', 'menu_day'], ink: ['#f2efe6', '#e8dcc0', '#b9302b'], door: [2, 1.45, 0.95, 0.3, 'card_open', 'hours', 'card_open', 'hours'],
};
const restaurant = { deep: 5.2, rows: [1.4, 3.2], light: [WARM, 0.9], even: 0.4, floor: boards, c: '#ece6d8', b: ['#4a2f1d', '#33241a', '#6a4527'], ...menu, ink: GOLD };
const bar = { deep: 4.8, rows: [1.4, 3.0], light: [WARM, 0.6], even: 0.35, floor: dark, c: '#cfc6b4', walls: ['#4b2f22', '#2f3b36', '#5a4632'], a: ['#7a2c25', '#2f3f36', '#1f1e1e', '#8a5a2c'], b: ['#3a2618', '#4a2f1d', '#2b1e16'], ...hours, ink: GOLD };
const shop = { deep: 5.0, rows: [1.7, 3.4], light: [WHITE, 1.3], even: 0.6, floor: pale, c: '#e6e2da', walls: ['#dcd8ce', '#cfd3d0', '#e2d9c6'], a: ['#8a3a33', '#31566b', '#3c5a45', '#4a4744'], b: ['#8a6a48', '#c9c4ba', '#5b4634'], ...hours, ink: PALE, after: 0.15 };
const market = { ...shop, light: [COLD, 1.0], even: 0.75, ...lamps('lamp_tube', 1.6, -0.6), a: ['#c0392b', '#2f7d4a', '#d08a2a', '#2f5fa0'], b: ['#d8d5cc', '#b7b2a6', '#8a6a48'], after: 0.3 };
const care = { ...shop, light: [WHITE, 1.4], floor: ['tiles', '#c9c9c4', '#a3a39e'], walls: ['#dfe3e0', '#d3dedb', '#e5dfd2'], b: ['#c9c4ba', '#d8d4ca', '#9a8468'] };
const film = { deep: 3.6, rows: [1.6, 2.8], light: [WHITE, 0.9], floor: tiles, walls: ['#cfc8ba'] };
const curtain = { lowTo: 1.24, curtain: 'cloth' }, lace = { lowTo: 1.3, curtain: 'lace' };

// An étkezde or a small inn; the word ÉTKEZDE also stands on snack bars (trade fast_food)
const etkezdek = [
  { ...etkezde, ...letters('words_etkezde'), ...lamps('lamp_dome', 1.9, 1.75), floor: chequers, ...curtain, near: [1.95, 0, 0.96, 0.4, 'guests_etkezde', 'table_chequer', 'guests_etkezde', 'table_chequer'], far: [2.0, 0, 0.8, 0.5, 'table_chequer', 'waiter', 'guests_etkezde', 'table_inn'],
    back: [2.5, 0, 1, 0, 'back_etkezde', 'back_coats', 'back_etkezde', 'back_pictures'] },
  { ...etkezde, ...letters('words_etkezde', 'words_restaurant'), ...lamps('lamp_globe', 1.9, 2.1), light: [SOFT, 1.0], floor: ['tiles', '#9a6a4c', '#5b4030'], ...lace, near: [2.0, 0, 0.96, 0.4, 'table_chequer', 'guests_etkezde', 'table_inn', 'guests_etkezde'],
    far: [2.5, 0, 0.9, 0.2, 'bar_man', 'table_chequer', 'bar_front', 'guests_etkezde'], back: [2.5, 0, 1, 0, 'back_pictures', 'back_etkezde', 'back_coats'] },
];

// Kádár étkezde, Klauzál tér 9, after photographs taken in the room: high, bright by day, pale blue walls that are cream above 4 m, small tables with red and white cloths.
const kadar = {
  deep: 4.7, rows: [1.45, 3.1], light: [WARM, 0.95], even: 0.55, after: 0.02, fall: 0.2, day: 1.7, walls: ['#c3d3dc'], upper: [4.0, '#e8dcc2'], c: '#efe9e2', a: ['#a9283a'], b: ['#a8713c'], ink: ['#6f1a28'],
  near: [1.9, 0, 1, 0.3, 'guests_kadar', 'table_kadar'], far: [1.9, 0, 1, 0.3, 'table_kadar', 'table_kadar', 'guests_kadar', 'table_kadar'],
};

export const OUTFITS = {
  empty: { hours: [0, 0, 0, 0.3], now: [
    { deep: 4.6, rows: [2.2, 3.2], light: [WHITE, 0.5], after: 0, floor: ['plain', '#8b857b'], walls: ['#c9c3b6', '#bdb6a6', '#d3cec2'], near: [2.2, 0, 0.4, 1, 'ladder'], back: [2.6, 0, 0.8, 0.5, 'back_door', null, 'back_door'], sheet: [1.3, 1.2, 0.8, 0.5, 'to_let'] },
    { deep: 3.6, rows: [2.0, 2.8], light: [WHITE, 0.5], after: 0, floor: ['boards', '#7a6a55'], walls: ['#b9b1a0', '#cdc4b0', '#a8a294'], film: 0.72, a: ['#b8b2a4', '#c9c2b2', '#8d8a82', '#b39a72'], sheet: [1.3, 1.2, 0.7, 0.5, 'to_let'] },
  ] },
  restaurant: { hours: [10.5, 22.5, 2, 0.15], now: [
    { ...restaurant, ...letters('words_restaurant'), ...lamps('lamp_shade', 1.9, 1.62), walls: ['#c9a06c', '#86503c', '#d8c6a4'], a: ['#7c2a26', '#8a5a2c', '#2f4a3a', '#5b3a22'],
      near: [2.05, 0, 0.92, 0.5, 'guests_cloth', 'table_cloth', 'guests_cloth', 'table_round'], far: [2.1, 0, 0.75, 0.6, 'table_cloth', 'waiter', 'guests_cloth', 'table_round'], back: [2.7, 0, 0.9, 0, 'back_bar', 'back_pictures'] },
    { ...restaurant, ...letters('words_restaurant', null), ...lamps('lamp_bulbs', 1.2, 1.7), light: [WARM, 0.8], walls: ['#2f4038', '#5a2f28', '#33404f'], a: ['#2f6b5a', '#b3763a', '#8a3a33', '#3d4a5f'], b: ['#8a5e38', '#6a4527', '#3a2a1e'],
      near: [2.2, 0, 0.92, 0.4, 'booth', 'guests_cafe', 'table_quick', 'guests_cloth'], far: [2.6, 0, 1, 0, 'bar_man', 'bar_front'], back: [2.7, 0, 1, 0, 'back_bar', 'back_drinks', 'back_bar', 'back_cafe'] },
    { ...restaurant, ...lamps('lamp_chandelier', 2.2, 1.95), light: [SOFT, 1.0], floor: ['chequers', '#c9c1b0', '#4a463f'], walls: ['#e0d4bb', '#9fae9f', '#c7a9a0'], a: ['#7c2a26', '#2f4a3a', '#33404f', '#a98a4a'],
      near: [2.1, 0, 0.92, 0.4, 'table_round', 'guests_cloth', 'table_round', 'table_cloth'], far: [2.1, 0, 0.7, 0.8, 'waiter', 'table_round', 'palm', 'guests_cloth'], back: [2.7, 0, 0.9, 0, 'back_pictures', 'back_wine'], front: [1.3, 0.34, 0.35, 0.3, 'plants_front'] },
  ], old: etkezdek },
  cafe: { hours: [7.3, 19.5, 2, 0.2], now: [
    { ...restaurant, deep: 4.8, ...letters('words_cafe'), ...lamps('lamp_globe', 1.8, 1.85), light: [SOFT, 1.1], walls: ['#dcd2bd', '#6f8a7a', '#c98f6a'], a: ['#a9502f', '#2f5a52', '#c9a04a', '#4a4744'], b: ['#9a6a3c', '#4a2f1d', '#2f2a26'],
      near: [1.85, 0, 0.9, 0.7, 'guests_cafe', 'table_cafe', 'guests_cafe', 'table_quick'], far: [2.0, 0, 0.9, 0.2, 'counter_cakes', 'assistant', 'bar_man', 'table_cafe'], back: [2.7, 0, 1, 0, 'back_cafe', 'back_bar', 'back_cafe', 'back_pictures'] },
    { ...restaurant, deep: 4.6, ...letters('words_cafe', null), ...lamps('lamp_bulbs', 1.1, 1.75), walls: ['#b9ada0', '#3a3f3d', '#efe7d6'], a: ['#c9b48a', '#3f5a4a', '#8a3a33', '#2f3a4a'], b: ['#b08250', '#8a5e38', '#3a2a1e'], floor: ['boards', '#a57a4c'],
      near: [1.85, 0, 0.9, 0.7, 'table_cafe', 'guests_cafe', 'sofa', 'guests_cafe'], far: [1.9, 0, 0.9, 0.2, 'counter_cakes', 'rubber_tree', 'counter_cakes', 'customer_woman'], back: [2.7, 0, 1, 0, 'back_cafe', 'back_pictures', 'back_bar'] },
  ], old: [
    { ...etkezde, ...letters('words_cafe', 'words_pastry'), ...lamps('lamp_globe', 1.8, 1.95), panel: [1.3, '#7a4a26'], floor: ['chequers', '#c9b89a', '#7a4a34'], ...curtain, a: ['#9a2f2a', '#b3763a', '#2f5a4a', '#7a3a52'], near: [1.85, 0, 0.92, 0.5, 'table_cafe', 'guests_cafe', 'table_quick', 'guests_cafe'],
      far: [2.3, 0, 1, 0, 'counter_cakes', 'bar_man'], back: [2.6, 0, 1, 0, 'back_bar', 'back_coats', 'back_drinks', 'back_pictures'], sheet: [1.3, 1.25, 0.6, 1, 'menu', 'ice_photo', 'menu'] },
  ] },
  pastry: { hours: [8.5, 18.5, 1.5, 0.3], now: [
    { ...restaurant, deep: 4.4, ...letters('words_pastry'), ...lamps('lamp_globe', 1.8, 2.0), light: [SOFT, 1.2], floor: ['chequers', '#d6cbb5', '#a5745a'], walls: ['#ead7bf', '#d7e0cf', '#e3c1b4'], a: ['#a8485a', '#5a7a5a', '#b3843a', '#7a3a2c'], b: ['#7a4a2a', '#c9bba5', '#4a2f1d'],
      front: [1.3, 0.36, 0.95, 0, 'cakes_front'], near: [1.9, 0, 0.85, 0.5, 'table_cafe', 'guests_cafe', 'table_cafe', 'guests_cafe'], far: [1.8, 0, 0.95, 0, 'counter_cakes', 'counter_cakes', 'assistant'], back: [2.6, 0, 1, 0, 'back_cafe', 'back_pictures'], sheet: [1.3, 1.3, 0.35, 1, 'ice_photo', 'menu'] },
  ] },
  bar: { hours: [13, 25, 3, 0.35], now: [
    { ...bar, ...letters('words_beer', null), ...lamps('lamp_bulbs', 1.1, 1.75), near: [1.8, 0, 0.9, 0.6, 'table_high', 'table_inn', 'table_high', 'customer_man'], far: [2.6, 0, 1, 0, 'bar_man', 'bar_man', 'bar_front'], back: [2.6, 0, 1, 0, 'back_drinks', 'back_bar', 'back_drinks'], sheet: [1.3, 1.1, 0.5, 1, 'poster_3', 'menu', 'poster_1'] },
    { ...bar, ...letters('words_beer'), ...lamps('lamp_dome', 1.7, 1.8), walls: ['#6d2f28', '#31413f', '#3a3532'], near: [2.1, 0, 0.9, 0.5, 'table_inn', 'booth', 'guests_cafe', 'table_high'], far: [2.6, 0, 1, 0, 'bar_front', 'bar_man'], back: [2.6, 0, 1, 0, 'back_drinks', 'back_pictures', 'back_drinks', 'back_screens'] },
  ], old: [
    { ...bar, ...letters('words_beer', 'words_etkezde'), ...lamps('lamp_dome', 1.9, 1.75), light: [WARM, 0.75], floor: ['tiles', '#8d6a4e', '#4f3a2a'], panel: [1.35, '#5b3a22'], walls: ['#cdb98c', '#b79a6a', '#c9c1a6'], a: ['#8a2f28', '#2f5a3f', '#7a4a26', '#a33a30'], ...curtain,
      near: [2.15, 0, 0.94, 0.4, 'table_inn', 'table_inn', 'guests_etkezde', 'table_high'], far: [2.6, 0, 1, 0, 'bar_man', 'bar_front'], back: [2.6, 0, 1, 0, 'back_drinks', 'back_etkezde', 'back_drinks', 'back_coats'], sheet: [1.3, 1.3, 0.5, 1, 'menu_day', 'menu'] },
  ] },
  fast_food: { hours: [9.5, 22, 3, 0.35], now: [
    { ...market, deep: 4.0, rows: [1.4, 2.7], light: [WHITE, 1.5], after: 0.15, ...letters('words_quick', null), floor: ['tiles', '#b5a894', '#7a7064'], walls: ['#e0ddd2', '#9a4030', '#dfc58a'], a: ['#c0392b', '#d08a2a', '#2f7d4a', '#33302e'],
      near: [1.85, 0, 0.85, 0.6, 'table_quick', 'customer_man', 'table_quick', 'customer_woman'], far: [1.8, 0, 1, 0, 'counter_shop', 'counter_meat', 'counter_shop'], back: [2.7, 0, 1, 0, 'back_menu', 'back_menu', 'fridge'], sheet: [1.3, 1.0, 0.5, 1, 'menu', 'sale', 'menu'], door: [2, 1.6, 0.9, 0.2, 'led_open', 'hours'] },
  ], old: etkezdek },
  bakery: { hours: [5.5, 17.5, 2, 0.4], now: [
    { ...shop, deep: 3.6, rows: [1.5, 2.3], light: [SOFT, 1.5], ...letters('words_bakery'), ...lamps('lamp_shade', 1.5, 1.95), walls: ['#d9b98c', '#e6dcc6', '#b98a5a'], a: ['#8a4a26', '#b3763a', '#5b3a22', '#a3432f'], b: ['#9a6a3c', '#7a4a2a', '#c9a878'], floor: tiles,
      front: [1.3, 0.34, 0.75, 0, 'bread_front'], near: [1.8, 0, 0.5, 1, 'customer_woman', null, 'customer_man'], far: [1.8, 0, 1, 0, 'counter_bread', 'counter_cakes', 'counter_bread', 'assistant'], back: [2.6, 0, 1, 0, 'back_bread'], sheet: [1.3, 1.12, 0.45, 0.8, 'bread_photo'] },
  ] },
  grocery: { hours: [6, 21, 2.5, 0.4], now: [
    { ...market, deep: 6.0, rows: [1.6, 3.4], ...letters('words_grocery', null), near: [1.75, 0, 0.92, 0.3, 'gondola_food', 'gondola_drink', 'customer_woman', 'gondola_food'], far: [1.75, 0, 1, 0, 'gondola_drink', 'gondola_care', 'gondola_food', 'fridge'], back: [1.7, 0, 1, 0, 'gondola_food', 'fridge', 'gondola_drink', 'fridge'],
      sheet: [1.3, 0.8, 0.45, 0.8, 'sale'], door: [2, 1.6, 0.8, 0.2, 'led_open', 'hours'] },
    { ...market, deep: 4.6, rows: [1.7, 3.0], front: [1.3, 0.34, 0.9, 0, 'crates_front', 'fruit_front', 'crates_front', 'wine_front'], near: [1.75, 0, 0.85, 0.3, 'gondola_drink', 'counter_shop', 'gondola_food', 'customer_man'], far: [1.75, 0, 1, 0, 'fridge', 'gondola_food', 'gondola_drink', 'fridge'], back: [1.7, 0, 1, 0, 'gondola_drink', 'gondola_food'],
      sheet: [1.3, 1.3, 0.3, 0.8, 'ice_photo', 'poster_2'], door: [2, 1.6, 0.9, 0.2, 'led_open', 'hours', 'led_open'] },
  ] },
  butcher: { hours: [6.5, 16.8, 1.2, 0.6], now: [
    { ...market, deep: 3.6, rows: [1.6, 2.2], ...letters('words_meat'), light: [WHITE, 1.3], floor: ['tiles', '#b9a79a', '#8a7a70'], walls: ['#e6e3da', '#dfe5e3'], panel: [2.0, '#e2e0d8'], front: [1.3, 0.34, 0.85, 0, 'sausage_front'], near: [1.8, 0, 0.4, 1, 'customer_woman', null, 'customer_man'], far: [1.8, 0, 1, 0, 'counter_meat', 'counter_meat', 'assistant'], back: [2.6, 0, 1, 0, 'back_tiles'] },
  ] },
  greengrocer: { hours: [6.8, 17.8, 1.2, 0.7], now: [
    { ...market, deep: 3.8, rows: [1.5, 2.8], light: [WHITE, 1.5], floor: tiles, walls: ['#d3d8c4', '#e0dccb', '#c3cfb4'], a: ['#2f7d4a', '#4a8a3a', '#d08a2a', '#2f6b45'], front: [1.35, 0.34, 1, 0, 'fruit_front'], near: [1.8, 0, 0.85, 0.3, 'stand_fruit', 'stand_fruit', 'customer_woman'], far: [1.8, 0, 1, 0, 'stand_fruit', 'counter_shop'], back: [1.7, 0, 0.9, 0, 'gondola_food', 'gondola_drink'] },
  ] },
  wine: { hours: [11, 19.5, 2, 0.4], now: [
    { ...shop, deep: 4.2, light: [WARM, 0.9], even: 0.4, ...lamps('lamp_spots', 1.7, -0.7), floor: boards, walls: ['#c9b394', '#7a3a34', '#d8cdb8'], b: ['#5b3a22', '#7a4a2a', '#3a2618'], front: [1.3, 0.34, 0.95, 0, 'wine_front'], near: [1.9, 0, 0.6, 0.6, 'table_high', null, 'customer_man'], far: [1.9, 0, 0.9, 0, 'counter_shop', 'gondola_drink'], back: [2.55, 0, 1, 0, 'back_wine'], ink: GOLD },
  ] },
  // By law nobody may see from the street into the shops of the state's tobacco licence: brown foil, a ring with the 18, what is sold in white words.
  tobacco: { hours: [6.8, 20.5, 2.5, 0.35], now: [
    { ...film, film: 0.97, a: ['#4a3226', '#3f2c22', '#54392a', '#45312a'], ink: ['#efe9dd'], lowTo: 1.2, low: [1.3, 0.5, 0.9, 0.2, 'words_tobacco'], topFrom: 9, sheet: [1.3, 1.36, 0.95, 0.15, 'ring_18'], door: [2, 1.45, 1, 0.2, 'card_open', 'ring_18', 'hours', 'led_open'], pull: [2, 0.92, 0.9, 0.4, 'stickers'] },
  ] },
  florist: { hours: [8.3, 18, 1.5, 0.45], now: [
    { ...shop, deep: 3.8, rows: [1.5, 2.7], ...lamps('lamp_spots', 1.7, -0.7), floor: tiles, walls: ['#d8dccb', '#cfd8cf', '#e6dfd0'], a: ['#3f6b4a', '#8a4a5a', '#5a7a5a', '#6b5a7a'], front: [1.38, 0.34, 1, 0, 'flowers_front', 'orchids_front', 'flowers_front', 'plants_front'], near: [1.8, 0, 0.95, 0.3, 'stand_flowers', 'palm', 'stand_flowers', 'rubber_tree'],
      far: [1.8, 0, 1, 0, 'counter_shop', 'stand_flowers', 'assistant'], back: [1.9, 0.5, 0.9, 0, 'stand_flowers', 'back_door', 'stand_flowers'] },
  ] },
  clothes: { hours: [9.6, 18.2, 1.2, 0.35], now: [
    { ...shop, ...lamps('lamp_spots', 1.7, -0.7), light: [WHITE, 1.5], floor: ['boards', '#a5815a'], front: [0.63, 0.34, 0.94, 0.4, 'dummy_dress', 'dummy_coat', 'dummy_shirt', 'dummy_dress'], near: [1.8, 0, 0.85, 0.5, 'rail_a', 'table_jumpers', 'rail_b', 'customer_woman'], far: [1.8, 0, 0.9, 0.3, 'rail_b', 'counter_shop', 'rail_a'], back: [2.5, 0, 1, 0, 'back_clothes'], sheet: [1.3, 1.0, 0.12, 1, 'sale'] },
    { ...shop, ...lamps('lamp_globe', 1.8, -1.4), light: [SOFT, 1.3], walls: ['#c7bfb0', '#a7a39c', '#d9c9b8'], floor: ['plain', '#9a958c'], front: [0.63, 0.34, 0.85, 0.4, 'dummy_man', 'dummy_shirt', 'dummy_man', 'dummy_coat'], near: [1.8, 0, 0.8, 0.5, 'rail_b', 'table_jumpers', 'rail_a'], far: [1.8, 0, 0.9, 0.3, 'counter_shop', 'rail_b'], back: [2.5, 0, 1, 0, 'back_clothes'] },
  ] },
  shoes: { hours: [9.6, 18.2, 1.2, 0.4], now: [
    { ...shop, ...lamps('lamp_spots', 1.7, -0.7), light: [WHITE, 1.5], floor: ['plain', '#8d857a'], front: [1.3, 0.34, 1, 0, 'shoes_front', 'bags_front', 'shoes_front'], near: [2.1, 0, 0.75, 0.5, 'waiting', 'customer_woman'], far: [1.8, 0, 0.8, 0.3, 'counter_shop', 'assistant'], back: [2.6, 0, 1, 0, 'back_shoes'] },
  ] },
  jewelry: { hours: [9.6, 17.6, 1, 0.75], now: [
    { ...shop, deep: 3.4, rows: [1.5, 2.3], light: [SOFT, 1.3], ...lamps('lamp_chandelier', 2.2, 2.0), floor: ['plain', '#5b4a44'], walls: ['#d9ccb4', '#7a3f46', '#c4b8a4'], b: ['#3a2618', '#5b3a22', '#c9b894'], front: [1.25, 0.6, 1, 0, 'jewels_front'], near: [1.6, 0, 0.5, 0.5, 'showcase', null], far: [1.75, 0, 1, 0, 'counter_shop', 'showcase', 'assistant'], back: [1.5, 0, 0.9, 0, 'showcase'], ink: GOLD },
  ] },
  books: { hours: [9.3, 18.3, 1.5, 0.3], now: [
    { ...shop, ...lamps('lamp_shade', 1.8, 2.1), light: [SOFT, 1.2], floor: boards, walls: ['#d8ccb4', '#9a8a70', '#c9cdc0'], front: [1.3, 0.34, 1, 0, 'books_front'], near: [1.75, 0, 0.9, 0.4, 'table_books', 'customer_woman', 'table_books', 'customer_man'], far: [1.8, 0, 0.8, 0.3, 'counter_shop', 'table_books'], back: [2.5, 0, 1, 0, 'back_books'], sheet: [1.3, 1.35, 0.25, 0.8, 'poster_0', 'poster_1'] },
  ] },
  gifts: { hours: [9.3, 18.5, 2, 0.45], now: [
    { ...shop, ...lamps('lamp_spots', 1.7, -0.7), front: [1.3, 0.34, 1, 0, 'souvenirs_front', 'china_front', 'souvenirs_front'], near: [1.8, 0, 0.7, 0.5, 'table_books', 'table_jumpers', 'customer_woman'], far: [1.8, 0, 0.8, 0.3, 'counter_shop', 'showcase', 'counter_shop'], back: [2.7, 0, 1, 0, 'back_gifts'] },
    { ...shop, ...lamps('lamp_tube', 1.7, -0.6), light: [WHITE, 1.4], front: [1.3, 0.34, 1, 0, 'china_front', 'cosmetics_front', 'orchids_front', 'souvenirs_front'], near: [1.8, 0, 0.7, 0.5, 'table_books', 'sideboard', 'customer_man'], far: [1.8, 0, 0.8, 0.3, 'counter_shop', 'showcase', 'counter_shop'], back: [2.7, 0, 1, 0, 'back_gifts', 'back_books', 'back_gifts'] },
  ] },
  antiques: { hours: [9.8, 17.3, 1, 0.55], now: [
    { ...shop, deep: 4.6, light: [WARM, 0.8], even: 0.4, ...lamps('lamp_chandelier', 2.0, 1.95), floor: dark, walls: ['#7a3a34', '#5b6a58', '#c4b390'], a: ['#7a2c2f', '#3f5a4a', '#8a6a3a', '#54465a'], b: ['#4a2f1d', '#5b3a22', '#33231a'], front: [1.45, 0.34, 1, 0, 'easel_front', 'china_front', 'armchair_front', 'china_front'], near: [1.9, 0, 0.9, 0.4, 'sideboard', 'sofa', 'sideboard', 'showcase'],
      far: [1.9, 0, 0.8, 0.4, 'sideboard', 'showcase', 'desk'], back: [2.4, 0, 1, 0, 'back_pictures'], ink: GOLD },
    { ...shop, deep: 5.2, light: [WHITE, 1.5], ...lamps('lamp_spots', 1.7, -0.6), after: 0.35, floor: ['plain', '#8d8a84'], walls: ['#e6e3dc'], front: [1.45, 0.3, 0.6, 0.2, 'easel_front', 'poster_2'], near: [2.4, 0, 0.35, 1, 'customer_woman', null, 'customer_man'], far: [2.4, 0, 0.5, 0.8, 'reception', null, 'waiting'], back: [2.4, 0.1, 1, 0, 'back_pictures'] },
  ] },
  optician: { hours: [8.8, 17.6, 1.2, 0.4], now: [
    { ...care, deep: 4.4, light: [WHITE, 1.3], ...lamps('lamp_spots', 1.7, -0.6), front: [1.3, 0.34, 1, 0, 'spectacles_front'], near: [1.8, 0, 0.7, 0.5, 'desk', 'desk_clerk', null], far: [1.8, 0, 0.8, 0.4, 'counter_shop', 'white_coat'], back: [2.5, 0, 1, 0, 'back_optic'], a: ['#2f5a8a', '#3a7a7a', '#8a3a33', '#4a4744'] },
  ] },
  pharmacy: { hours: [7.6, 18.6, 2, 0.25], now: [
    { ...care, deep: 4.2, light: [WHITE, 1.35], ...lamps('lamp_tube', 1.7, -0.6), a: ['#2f8a5a', '#3a9a7a', '#2f7d4a', '#4a8aa0'], front: [1.3, 0.34, 0.9, 0, 'pharmacy_front', 'pharmacy_front', 'cosmetics_front'], near: [1.8, 0, 0.45, 1, 'customer_woman', null, 'customer_man', 'waiting'], far: [1.7, 0, 1, 0, 'counter_shop', 'white_coat', 'counter_shop'], back: [2.55, 0, 1, 0, 'back_pharmacy'],
      topFrom: 1.86, top: [1.3, 1.98, 0.7, 0, 'led_frame'] },
  ] },
  drugstore: { hours: [7.8, 19.3, 1.2, 0.35], now: [
    { ...market, deep: 6.0, rows: [1.7, 3.4], light: [WHITE, 1.4], front: [1.3, 0.34, 0.85, 0, 'cosmetics_front'], near: [1.75, 0, 0.9, 0.3, 'gondola_care', 'gondola_care', 'customer_woman'], far: [1.75, 0, 1, 0, 'gondola_care', 'counter_shop'], back: [1.7, 0, 1, 0, 'gondola_care'], a: ['#2f4f96', '#a33a5a', '#c0392b', '#2f8a7a'], sheet: [1.3, 1.0, 0.25, 0.8, 'sale'] },
  ] },
  hairdresser: { hours: [8.3, 18.5, 1.7, 0.4], now: [
    { ...shop, deep: 4.0, rows: [1.6, 2.8], light: [WHITE, 1.4], ...lamps('lamp_tube', 1.6, -0.6), ...letters('words_hair', null), floor: tiles, walls: ['#e0d9cc', '#c9b6bd', '#d3dbd6'], a: ['#a3303a', '#2b2a2c', '#5a3a6b', '#2f5a6b'], b: ['#c9c4ba', '#5b4634', '#8d8a84'], front: [1.3, 0.34, 0.4, 0, 'hair_front', null],
      near: [1.45, 0, 0.92, 0.3, 'haircut', 'chair_barber', 'chair_barber', 'haircut'], far: [2.1, 0, 0.8, 0.4, 'waiting', 'reception', 'assistant'], back: [2.4, 0, 1, 0, 'back_salon'], sheet: [0.64, 0.5, 0.7, 0.2, 'hair_style'] },
    { ...shop, deep: 4.0, rows: [1.6, 2.8], light: [SOFT, 1.2], ...lamps('lamp_ring', 1.6, -1.6), floor: ['boards', '#8a6a48'], walls: ['#3f4a48', '#e6dccb', '#b98a76'], a: ['#2b2a2c', '#7a4a3a', '#c9a9a0', '#3a4a5f'], b: ['#4a3a2e', '#8a6a48', '#2b2623'],
      near: [1.45, 0, 0.9, 0.3, 'chair_barber', 'haircut', 'rubber_tree', 'chair_barber'], far: [2.2, 0, 0.9, 0.3, 'reception', 'sofa', 'waiting'], back: [2.4, 0, 1, 0, 'back_salon'], sheet: [1.3, 1.2, 0.35, 0.9, 'hair_style', 'menu'] },
  ] },
  electronics: { hours: [9.3, 17.8, 1.2, 0.5], now: [
    { ...shop, light: [COLD, 1.25], ...lamps('lamp_tube', 1.7, -0.6), after: 0.25, floor: ['plain', '#7f7d79'], front: [1.3, 0.34, 1, 0, 'phones_front'], near: [1.7, 0, 0.7, 0.4, 'showcase', 'desk', 'customer_man'], far: [1.8, 0, 0.9, 0.2, 'counter_shop', 'showcase', 'desk_clerk'], back: [2.5, 0, 1, 0, 'back_screens'], sheet: [1.3, 1.1, 0.25, 0.8, 'sale', 'poster_2'] },
  ] },
  furniture: { hours: [9.6, 17.7, 1, 0.3], now: [
    { ...shop, deep: 6.0, rows: [1.8, 3.8], light: [SOFT, 1.3], ...lamps('lamp_shade', 2.1, 1.95), after: 0.3, floor: ['boards', '#a5815a'], walls: ['#d9d0be', '#7f8d84', '#c2a48c'], a: ['#31566b', '#7f8d84', '#b3763a', '#6b3f4a'], front: [1.35, 0.1, 0.9, 0, 'armchair_front'], near: [2.15, 0, 0.92, 0.4, 'sofa', 'sideboard', 'bed', 'sofa'], far: [2.1, 0, 0.9, 0.4, 'sideboard', 'table_quick', 'sofa', 'table_cafe'], back: [2.4, 0, 0.9, 0, 'back_pictures', 'back_clothes'] },
  ] },
  hardware: { hours: [7.8, 16.6, 1.4, 0.65], now: [
    { ...shop, light: [COLD, 1.4], ...lamps('lamp_tube', 1.7, -0.6), floor: ['plain', '#8a857b'], a: ['#c0692b', '#2f5fa0', '#a33a30', '#2f6b45'], front: [1.35, 0.34, 1, 0, 'tools_front'], near: [1.8, 0, 0.8, 0.4, 'gondola_tools', 'counter_shop', 'customer_man'], far: [1.8, 0, 0.95, 0.1, 'counter_shop', 'gondola_tools'], back: [2.55, 0, 1, 0, 'back_tools'] },
  ] },
  sports: { hours: [9.6, 17.8, 1.2, 0.45], now: [
    { ...shop, ...lamps('lamp_spots', 1.7, -0.7), light: [WHITE, 1.5], floor: ['plain', '#77746e'], front: [1.3, 0.34, 1, 0, 'sports_front', 'shoes_front', 'sports_front'], near: [1.8, 0, 0.85, 0.4, 'rail_a', 'table_jumpers', 'rail_b', 'customer_man'], far: [1.8, 0, 0.9, 0.3, 'counter_shop', 'rail_b'], back: [2.5, 0, 1, 0, 'back_shoes', 'back_gym', 'back_clothes'] },
  ] },
  pet: { hours: [8.8, 18, 1, 0.5], now: [
    { ...market, deep: 4.6, light: [WHITE, 1.3], front: [1.35, 0.34, 1, 0, 'pets_front'], near: [1.6, 0, 0.9, 0.3, 'cages', 'gondola_tools', 'cages', 'customer_woman'], far: [1.7, 0, 1, 0, 'gondola_care', 'counter_shop', 'cages'], back: [1.7, 0, 1, 0, 'cages', 'gondola_drink', 'gondola_care'] },
  ] },
  office: { hours: [7.8, 16.8, 1.6, 0.12], now: [
    { ...shop, light: [WHITE, 1.4], ...lamps('lamp_tube', 1.8, -0.7), ...letters('words_office', null, null), floor: ['plain', '#6f7378'], walls: ['#dcdcd6', '#ccd5da', '#d8d2c2'], a: ['#2f4f7a', '#4a4744', '#2f6b6b', '#8a3a33'], b: ['#b08a5c', '#d6d2c8', '#7a7570'],
      near: [1.85, 0, 0.9, 0.5, 'desk_clerk', 'desk', 'desk_clerk', 'rubber_tree'], far: [2.0, 0, 0.8, 0.4, 'desk', 'waiting', 'reception', 'desk_clerk'], back: [2.7, 0, 1, 0, 'back_office'], sheet: [1.3, 1.2, 0.25, 0.9, 'menu', 'poster_2'] },
    { ...shop, light: [WHITE, 1.3], ...lamps('lamp_tube', 1.8, -0.7), floor: tiles, front: [1.3, 0.34, 0.95, 0, 'sheets_front', 'stand_front', 'office_front', 'sheets_front'], near: [2.0, 0, 0.85, 0.5, 'desk_clerk', 'desk'], far: [2.2, 0, 0.8, 0.4, 'reception', 'desk_clerk'], back: [2.7, 0, 1, 0, 'back_office'], a: ['#a33a30', '#2f4f7a', '#2f6b45', '#c08a2f'] },
    { ...shop, light: [WHITE, 1.3], ...lamps('lamp_tube', 1.8, -0.7), ...letters('words_office'), floor: tiles, film: 0, lowTo: 1.55, low: [1.3, 0.3, 0, 0, null], front: [1.3, 0.34, 0.5, 0.2, 'office_front', 'stand_front'], near: [1.9, 0, 0.9, 0.5, 'desk', 'desk_clerk', 'waiting'], far: [2.2, 0, 0.9, 0.3, 'reception'], back: [2.7, 0, 1, 0, 'back_office', 'back_door'] },
  ] },
  lobby: { hours: [-1, 24, 0, 0], now: [
    { ...restaurant, deep: 6.5, rows: [1.9, 4.2], light: [SOFT, 1.1], ...lamps('lamp_chandelier', 2.4, 2.1), floor: ['tiles', '#c4b8a2', '#8d8272'], walls: ['#e0d4bb', '#a89a80', '#7a3f3a'], a: ['#7a2c2f', '#2f4a5f', '#a98a4a', '#4a4744'], sheet: undefined, near: [2.2, 0, 0.75, 0.5, 'sofa', 'palm', 'sofa', 'rubber_tree'], far: [2.4, 0, 0.95, 0.2, 'reception', 'desk_clerk', 'reception', 'customer_man'], back: [2.4, 0, 0.9, 0, 'back_pictures', 'back_office'] },
  ] },
  surgery: { hours: [7.8, 18, 2, 0.12], now: [
    { ...care, film: 0, light: [COLD, 1.5], ...lamps('lamp_tube', 1.8, -0.7), ...letters('words_surgery'), topFrom: 1.7, top: [1.3, 1.76, 0.8, 0, 'words_surgery'], ink: ['#2f5a8a', '#2f7a6a', '#4a4744'], near: [2.1, 0, 0.9, 0.4, 'waiting', 'rubber_tree', 'waiting', 'customer_woman'], far: [2.3, 0, 0.95, 0.2, 'reception', 'white_coat', 'reception'], back: [2.6, 0, 1, 0, 'back_door', 'back_office'] },
    { ...care, film: 0.8, light: [COLD, 1.4], a: ['#cfd6d6', '#d8dcd8', '#c3d2cf', '#dcd8cc'], ...letters('words_surgery'), topFrom: 1.5, top: [1.3, 1.6, 0.9, 0, 'words_surgery'], ink: ['#2f5a8a', '#2f7a6a', '#8a3a33'], near: [2.1, 0, 0.9, 0.4, 'waiting'], back: [2.6, 0, 1, 0, 'back_door'] },
  ] },
  classroom: { hours: [7.2, 16.3, 1.4, 0.05], now: [
    { ...shop, deep: 6.0, rows: [1.8, 3.6], light: [WHITE, 1.4], ...lamps('lamp_tube', 1.8, -0.7), floor: ['plain', '#b08a5c'], walls: ['#e6d9a8', '#c9dcc4', '#d3dde2'], a: ['#c9a878', '#b98a5a', '#d0b890', '#a8845c'], b: ['#2f6b8a', '#2f7d4a', '#8a3a33'], near: [2.0, 0, 0.92, 0.3, 'school', 'children', 'school'], far: [2.0, 0, 0.92, 0.3, 'school'], back: [2.5, 0, 1, 0, 'back_school', 'back_books'],
      sheet: [0.95, 1.2, 0.65, 0.6, 'paper_flowers'], ink: PALE },
  ] },
  gym: { hours: [6, 21.5, 1.5, 0.05], now: [
    { ...shop, deep: 6.0, rows: [1.6, 3.6], light: [COLD, 1.0], ...lamps('lamp_tube', 1.7, -0.6), floor: ['plain', '#3f4144'], walls: ['#d8d6d0', '#4a4f55', '#8f4a36'], near: [2.4, 0, 0.95, 0.3, 'treadmill', 'weights', 'treadmill'], far: [2.0, 0, 0.9, 0.4, 'weights', 'treadmill', 'customer_man'], back: [2.5, 0, 1, 0, 'back_gym'], sheet: [1.3, 1.1, 0.3, 0.8, 'poster_3'] },
  ] },
  laundry: { hours: [7.3, 19, 1.5, 0.3], now: [                     // cleaners, menders and launderettes: the clothes on the rail and the machines
    { ...care, deep: 3.8, rows: [1.6, 2.6], light: [WHITE, 1.1], ...lamps('lamp_tube', 1.7, -0.6), after: 0.2, front: [1.3, 0.34, 0.6, 0, 'sewing_front', null, 'sewing_front'], near: [1.8, 0, 0.5, 0.6, 'rail_a', null, 'customer_woman'], far: [1.8, 0, 1, 0, 'counter_shop', 'counter_shop', 'assistant'],
      back: [2.5, 0, 1, 0, 'back_cleaned', 'washers', 'back_cleaned'], a: ['#2f5fa0', '#2f8a9a', '#c0692b', '#4a4744'] },
  ] },
  posters: { hours: [10, 22, 1.5, 0.03], now: [
    { ...restaurant, deep: 5.5, light: [SOFT, 1.1], ...lamps('lamp_globe', 2.0, 2.3), floor: ['tiles', '#9a8f80', '#6a6258'], walls: ['#8a2f2f', '#d9ccb4', '#3a3f4a'], sheet: [0.62, 0.62, 0.95, 0.1, 'poster_0', 'poster_1', 'poster_2', 'poster_3'], topFrom: 1.5, top: [0.62, 1.52, 0.9, 0.1, 'poster_2', 'poster_3', 'poster_0', 'poster_1'], near: [2.4, 0, 0.4, 0.6, 'sofa', 'palm'], far: [2.4, 0, 0.9, 0.2, 'reception', 'desk_clerk'], back: [2.4, 0, 1, 0, 'back_pictures', 'back_screens'] },
  ] },
  covered: { hours: [8.8, 20.5, 2, 0.4], now: [
    { ...film, film: 0.94, a: ['#2f4a3a', '#7a2c2f', '#2f3f5a', '#3a3a3d'], ink: ['#efe9dd', '#e6c65a', '#efe9dd'], sheet: [1.3, 0.9, 0.7, 0.4, 'poster_3', 'poster_2', 'poster_0', 'poster_1'], door: [2, 1.6, 1, 0.2, 'led_open', 'hours'], pull: [2, 0.92, 1, 0.4, 'stickers'] },
  ] },
  beauty: { hours: [8.8, 18.7, 1.5, 0.3], now: [
    { ...shop, deep: 4.0, rows: [1.6, 2.8], light: [SOFT, 1.3], ...lamps('lamp_globe', 1.7, 1.95), floor: ['boards', '#b08a5c'], walls: ['#eadfd8', '#d9bfc0', '#cdd8d1'], a: ['#a8606e', '#7a5a6b', '#5a7a72', '#b3843a'], b: ['#d8cfc4', '#b08a5c', '#8a6a5a'], front: [1.3, 0.34, 0.5, 0, 'orchids_front', null],
      near: [2.3, 0, 0.95, 0.2, 'table_nails'], far: [2.1, 0, 0.85, 0.3, 'reception', 'sofa', 'waiting'], back: [2.4, 0, 1, 0, 'back_polish', 'back_door', 'back_polish'], sheet: [1.3, 1.2, 0.45, 0.8, 'hair_style', 'menu'] },
    { ...shop, deep: 3.6, rows: [1.6, 2.6], light: [SOFT, 1.1], film: 0.8, a: ['#d6c3b2', '#cbb0aa', '#b9c4b8', '#ddd2c2'], walls: ['#e3d6c8'], near: [2.1, 0, 0.8, 0.5, 'waiting', 'rubber_tree'], back: [2.4, 0, 1, 0, 'back_door'], sheet: [1.3, 1.15, 0.7, 0.5, 'hair_style', 'menu', 'hair_style'], ink: ['#7a4a52', '#5a4a3a'] },
  ] },
  repair: { hours: [8.3, 17.2, 1, 0.65], now: [
    { ...shop, deep: 3.2, rows: [1.5, 2.2], light: [WHITE, 1.2], ...lamps('lamp_tube', 1.7, -0.6), floor: tiles, walls: ['#d8d0bd', '#c9c4b4', '#dcc7ab'], b: ['#8a6a48', '#6a4527', '#b08a5c'], front: [1.3, 0.34, 1, 0, 'repair_front', 'sewing_front', 'repair_front'], near: [1.8, 0, 0.4, 1, 'customer_man', null, 'customer_woman', null],
      far: [1.7, 0, 1, 0, 'counter_shop', 'counter_shop', 'assistant'], back: [2.5, 0, 1, 0, 'back_keys'] },
  ] },
  paper: { hours: [8.3, 17.4, 1, 0.5], now: [
    { ...shop, light: [COLD, 1.3], ...lamps('lamp_tube', 1.7, -0.6), floor: ['plain', '#8a8780'], walls: ['#e0dfd8', '#cdd6da', '#ddd3bd'], a: ['#2f5fa0', '#c0392b', '#2f7d4a', '#d08a2a'], front: [1.3, 0.34, 1, 0, 'paper_front'], near: [2.0, 0, 0.8, 0.4, 'copier', 'customer_man', 'copier', 'customer_woman'],
      far: [1.8, 0, 1, 0, 'counter_shop', 'counter_shop', 'assistant'], back: [2.7, 0, 1, 0, 'back_office'], sheet: [1.3, 1.1, 0.3, 0.8, 'poster_2', 'poster_0'] },
  ] },
  household: { hours: [8.8, 18, 1.3, 0.5], now: [
    { ...market, deep: 4.8, rows: [1.7, 3.2], front: [1.3, 0.34, 1, 0, 'household_front'], near: [1.75, 0, 0.9, 0.3, 'gondola_care', 'gondola_tools', 'customer_woman', 'gondola_care'], far: [1.75, 0, 1, 0, 'gondola_tools', 'counter_shop', 'gondola_care'], back: [1.7, 0, 1, 0, 'gondola_care', 'gondola_tools'], sheet: [1.3, 1.1, 0.3, 0.8, 'sale'] },
  ] },
  toys: { hours: [9.5, 18.2, 1, 0.45], now: [
    { ...shop, ...lamps('lamp_spots', 1.7, -0.7), light: [WHITE, 1.4], a: ['#c0392b', '#d08a2a', '#2f7d4a', '#2f5fa0'], front: [1.3, 0.34, 1, 0, 'toys_front'], near: [1.8, 0, 0.55, 0.8, 'customer_woman', 'table_books', null], far: [1.8, 0, 0.7, 0.4, 'counter_shop'], back: [2.7, 0, 1, 0, 'back_toys'] },
  ] },
  bicycles: { hours: [9.5, 17.8, 1, 0.45], now: [
    { ...shop, ...lamps('lamp_spots', 1.7, -0.7), light: [WHITE, 1.5], floor: ['plain', '#77746e'], a: ['#2f5fa0', '#c0392b', '#2f7d4a', '#d08a2a'], rows: [1.0, 3.0], near: [2.1, 0.06, 0.92, 0.3, 'bike_front', 'bikes', 'bike_front'], far: [1.9, 0, 0.9, 0.3, 'counter_shop', 'bikes'], back: [2.5, 0, 1, 0, 'back_tools'] },
  ] },
  fabric: { hours: [9.3, 17.8, 1, 0.4], now: [
    { ...shop, ...lamps('lamp_tube', 1.7, -0.6), light: [SOFT, 1.3], walls: ['#e2dccf', '#d9cdb9', '#cdd5d6'], b: ['#8a6a48', '#c9b08a', '#5b4634'], front: [1.3, 0.34, 1, 0, 'sewing_front'], near: [1.8, 0, 0.85, 0.3, 'table_jumpers', 'customer_woman', 'table_jumpers'],
      far: [1.8, 0, 0.9, 0.2, 'counter_shop', 'table_jumpers', 'assistant'], back: [2.6, 0, 1, 0, 'back_clothes'] },
  ] },
  china: { hours: [9.6, 18.3, 1, 0.4], now: [
    { ...shop, ...lamps('lamp_spots', 1.7, -0.7), light: [SOFT, 1.4], walls: ['#e2dccf', '#cdd5d6', '#d9cdb9'], b: ['#5b4634', '#8a6a48', '#c9c4ba'], front: [1.3, 0.34, 1, 0, 'porcelain_front'], near: [1.9, 0, 0.7, 0.5, 'sideboard', 'showcase', 'customer_woman', 'showcase'],
      far: [1.8, 0, 0.8, 0.3, 'counter_shop', 'showcase', 'counter_shop'], back: [2.7, 0, 1, 0, 'back_gifts'] },
  ] },
  sweets: { hours: [9.6, 19.3, 1, 0.3], now: [
    { ...shop, ...lamps('lamp_spots', 1.7, -0.7), light: [SOFT, 1.4], floor: boards, walls: ['#ead9c4', '#5b3a2a', '#d9c9b4'], a: ['#6a2c2a', '#8a5a2a', '#3a2620'], b: ['#5b3a22', '#c9b08a', '#3a2618'], front: [1.3, 0.36, 1, 0, 'chocolates_front'],
      near: [1.9, 0, 0.6, 0.5, 'showcase', 'customer_woman', null, 'showcase'], far: [1.8, 0, 0.95, 0.2, 'counter_shop', 'assistant', 'counter_shop'], back: [2.7, 0, 1, 0, 'back_gifts'] },
  ] },
  coffee: { hours: [9.3, 18.7, 1, 0.3], now: [
    { ...shop, ...lamps('lamp_spots', 1.7, -0.7), light: [SOFT, 1.3], floor: boards, walls: ['#5b4634', '#d8cdb8', '#3f3a36'], a: ['#6a3b24', '#2f5a45', '#a8782c', '#3a3633'], b: ['#5b3a22', '#3a2618', '#8a6a48'], front: [1.3, 0.34, 1, 0, 'coffee_front'],
      near: [1.8, 0, 0.6, 0.5, 'table_cafe', 'customer_woman', null, 'table_cafe'], far: [1.8, 0, 0.95, 0.2, 'counter_shop', 'assistant', 'counter_shop'], back: [2.6, 0, 1, 0, 'back_cafe', 'back_gifts'] },
  ] },
  // ---- rooms of single places ----
  // The map gives the hours (Tu-Sa 11:00-17:00).  The left third of the opening (piece shop_tall, 2.2 m wide) is the door; the pane over the window beside it carries the lettering, the menu hangs in the first of
  // the four cells of the window, beside the door, and the glazed lobby fills the first half of the room, behind the door.
  kadar: { hours: [11, 17, 0, 0], now: [
    { ...kadar, inOrder: true, window: [0.432, 0.955], panel: [1.3, '#a8622c'], floor: ['chequers', '#d8d4ca', '#232222'], ...lamps('lamp_iron', 4.6, 3.05), near: [2.3, 0, 1, 0, 'lobby_kadar', 'guests_kadar'],
      topFrom: 2.1, top: [1.2, 2.33, 1, 0, 'kadar_glass'], sheet: [0.3, 1.6, 1, 0, 'kadar_menu', null, null, null], door: [0.95, 1.5, 1, 0, 'kadar_door'], back: [2.4, 0, 1, 0, 'back_kadar', 'back_kadar_hall', 'back_kadar_hall', 'back_kadar_hall'] },
  ] },
  kadar_hall: { hours: [11, 17, 0, 0], now: [
    { ...kadar, window: [0, 1], floor: ['boards', '#b3824a'], ...lamps('lamp_cluster', 2.3, 3.0), back: [2.4, 0, 1, 0, 'back_kadar_hall', 'back_kadar_hall', 'back_coats', 'back_kadar_hall'] },
  ] },
};
