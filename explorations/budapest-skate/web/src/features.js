// The parts of the game, in the order in which they are updated and drawn.
import { City } from './world/city.js';
import { Far } from './world/far.js';
import { Solid } from './world/solid.js';
import { Models } from './world/models.js';
import { Landmarks } from './world/landmarks.js';
import { Explore } from './game/explore.js';
import { Paint } from './game/paint.js';
import { Pencil } from './render/pencil.js';

export const FEATURES = [City, Far, Solid, Models, Landmarks, Explore, Paint, Pencil];
