// The parts of the game, in the order in which they are updated and drawn.
import { City } from './world/city.js';
import { Far } from './world/far.js';
import { Solid } from './world/solid.js';
import { Models } from './world/models.js';
import { Landmarks } from './world/landmarks.js';
import { Edges } from './world/edges.js';
import { Skate } from './game/skate.js';
import { Chase } from './game/chase.js';
import { Explore } from './game/explore.js';

export const FEATURES = [City, Far, Solid, Models, Landmarks, Edges, Skate, Chase, Explore];
