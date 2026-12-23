// The parts of the game, in the order in which they are updated and drawn.
import { City } from './world/city.js';
import { Solid } from './world/solid.js';
import { Paint } from './game/paint.js';
import { Pencil } from './render/pencil.js';

export const FEATURES = [City, Solid, Paint, Pencil];
