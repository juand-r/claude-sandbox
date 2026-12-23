// The parts of the game, in the order in which they are updated and drawn.
import { City } from './world/city.js';
import { Far } from './world/far.js';
import { Lamps } from './world/lamps.js';
import { Solid } from './world/solid.js';
import { Trees } from './world/trees.js';
import { Grass } from './world/grass.js';
import { Models } from './world/models.js';
import { Landmarks } from './world/landmarks.js';
import { Clouds } from './render/clouds.js';
import { Weather } from './render/weather.js';
import { Lights } from './render/lights.js';
import { Probe } from './render/reflect.js';
import { Explore } from './game/explore.js';

export const FEATURES = [Clouds, City, Far, Lamps, Solid, Trees, Grass, Models, Landmarks, Probe, Lights, Explore, Weather];
