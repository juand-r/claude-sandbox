// The parts of the game, in the order in which they are updated and drawn.
import { City } from './world/city.js';
import { Far } from './world/far.js';
import { Lamps } from './world/lamps.js';
import { Solid } from './world/solid.js';
import { Models } from './world/models.js';
import { Landmarks } from './world/landmarks.js';
import { Lights } from './render/lights.js';
import { Probe } from './render/reflect.js';
import { Explore } from './game/explore.js';
import { Save } from './core/save.js';
import { Score } from './game/score.js';
import { Districts } from './game/districts.js';
import { Missions } from './game/missions.js';
import { Marks } from './game/mission_marks.js';
import { End } from './game/mission_end.js';

// Save comes first: the others ask it for their state.  The rules come after everything that moves (skating, paint, enemy).
export const FEATURES = [Save, City, Far, Lamps, Solid, Models, Landmarks, Probe, Lights, Explore, Score, Districts, Missions, Marks, End];
