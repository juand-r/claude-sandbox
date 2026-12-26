// The year of the plants in Budapest, as shares 0..1 for a day of the year.
import { clamp, smooth } from './math.js';

// What turns the greens of the data into those of photographs: 329 pictures of Budapest have leaves and lawns 1.22 times as green as red (median, on the screen), the game had 1.33.
export const OLIVE = [1.09, 0.93, 1.02];

// Leaves on the trees (out by the end of April, gone by late November), autumn colour (all of October), dry grass (August).
export const seasonAt = (d) => [smooth(88, 122, d) * (1 - smooth(300, 332, d)), smooth(262, 300, d), clamp(smooth(170, 215, d) - smooth(250, 290, d), 0, 1)];
