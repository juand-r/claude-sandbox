// The parts of the game, in the order in which they are updated and drawn.
import { City } from './world/city.js';
import { Solid } from './world/solid.js';
import { Clouds } from './render/clouds.js';

export const FEATURES = [Clouds, City, Solid];
