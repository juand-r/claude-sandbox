// The parts of the game, in the order in which they are updated and drawn.
import { City } from './world/city.js';
import { Nearby } from './world/nearby.js';
import { Marks } from './world/marks.js';
import { Props } from './world/props.js';
import { Lines } from './world/lines.js';
import { Wires } from './world/wires.js';
import { Names } from './world/names.js';
import { Far } from './world/far.js';
import { Lamps } from './world/lamps.js';
import { Solid } from './world/solid.js';
import { Models } from './world/models.js';
import { Landmarks } from './world/landmarks.js';
import { Transit } from './world/transit.js';
import { Traffic } from './world/traffic.js';
import { People } from './world/people.js';
import { Clouds } from './render/clouds.js';
import { Weather } from './render/weather.js';
import { Lights } from './render/lights.js';
import { Probe } from './render/reflect.js';
import { Explore } from './game/explore.js';
import { Save } from './core/save.js';
import { Score } from './game/score.js';
import { Districts } from './game/districts.js';
import { Missions } from './game/missions.js';
import { Marks as MissionMarks } from './game/mission_marks.js';
import { End } from './game/mission_end.js';

export const FEATURES = [Save, Clouds, City, Nearby, Marks, Far, Lamps, Solid, Models, Props, Lines, Wires, Names, Landmarks, Transit, Traffic, People, Probe, Lights, Explore, Score, Districts, Missions, MissionMarks, End, Weather];
