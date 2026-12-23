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
import { Audio } from './audio/audio.js';
import { Edges } from './world/edges.js';
import { Skate } from './game/skate.js';
import { Chase } from './game/chase.js';
import { Paint } from './game/paint.js';
import { Pencil } from './render/pencil.js';

export const FEATURES = [Clouds, City, Nearby, Marks, Far, Lamps, Solid, Models, Props, Lines, Wires, Names, Landmarks, Edges, Transit, Traffic, People, Probe, Lights, Skate, Chase, Explore, Paint, Pencil, Audio, Weather];
