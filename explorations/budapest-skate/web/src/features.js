// The parts of the game, in the order in which they are updated and drawn.
import { City } from './world/city.js';
import { Solid } from './world/solid.js';
import { Models } from './world/models.js';
import { Landmarks } from './world/landmarks.js';
import { Explore } from './game/explore.js';

export const FEATURES = [City, Solid, Models, Landmarks, Explore];
