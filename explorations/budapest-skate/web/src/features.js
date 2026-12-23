// The parts of the game, in the order in which they are updated and drawn.
import { City } from './world/city.js';
import { Far } from './world/far.js';
import { Lamps } from './world/lamps.js';
import { Solid } from './world/solid.js';
import { Models } from './world/models.js';
import { Landmarks } from './world/landmarks.js';
import { Clouds } from './render/clouds.js';
import { Weather } from './render/weather.js';
import { Lights } from './render/lights.js';
import { Probe } from './render/reflect.js';
import { Explore } from './game/explore.js';
import { Ui } from './ui/ui.js';

// The interface comes first: while a page is open it takes the keys away from the others.
export const FEATURES = [Ui, Clouds, City, Far, Lamps, Solid, Models, Landmarks, Probe, Lights, Explore, Weather];
