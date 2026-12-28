// What the town map looks like, like an engraved plan: washes for town, parks and water, hatched blocks, lines along the shores, strokes on the hills.
// The large map (map_plate.js) and the small one in the corner (map_draw.js) follow the same rules.
export const INK = { paper: '#f4f0e6', town: '#eadfcb', block: '#dcbfae', edge: '#8d6f62', street: '#fffdf7', main: '#f6e3b0', casing: '#8a8378', water: '#c4dbe2', shore: '#5f8ba1', wood: '#c3cfa4', park: '#d5dfb6', grave: '#d3d8bd', hill: '#9c7c5b', rail: '#4a4a50', tram: '#b0503a', path: '#a39a86', district: '#a63a24', text: '#262a32' };
export const LEAD = '#f7f5f0', FADED = 0.78, PALE = 0.4;           // where there is no paint yet the map is a pencil drawing: how much of the colour goes (water must stay water), how much white lies over the rest
export const GREENS = [['w', INK.wood], ['g', INK.park], ['y', INK.grave]];
// Width of a street in metres by class (0 motorway .. 5 lane, 6 path, 7 steps)
export const WIDTH = [22, 20, 17, 14, 9.5, 9, 3, 4], ORDER = [5, 4, 3, 2, 1, 0], CASED = 2.6;      // order of drawing; smallest width in pixels at which a street is drawn as two lines
export const FROM = [0, 0, 0, 0.045, 0.11, 0.11, 0.5, 0.7];        // pixels per metre from which on a class is shown
export const least = (k) => (k < 4 ? 1.7 - k * 0.2 : 1.1);         // pixels that a street has at least
