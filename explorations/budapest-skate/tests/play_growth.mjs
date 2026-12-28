// Does the memory of the game grow?  Five minutes of riding through Pest and five of flying round the city.  After each minute one line tells what is held, and at the end what became more.
//
//   node tests/play_page.mjs tests/play_growth.mjs dir --size 480x270 --tier low --fps 30 --memory
//
// The number of regions near the camera goes up and down, and textures, buffers and arrays with it: the flight ends where it began, so that its first and last minute can be compared.
import { pilot, numbers, PLACES, START } from './play_ride.mjs';

const RIDE = 5, FLY = 5;                                           // minutes
const TOUR = [[1090, -420], [-900, -1500], [-2400, 600], [300, 2600], [2900, 2100], [3600, -1500], [1500, -3400], [-300, -2600], [1090, -420]];      // about 17 km
const HEIGHT = 220, SPEED = 60;                                    // metres above the sea (the roofs of Pest end at 130), metres a second

// Runs in the page: flies from place to place.
function flight(places, height, speed) {
  const G = window.game, fly = window.ride = { way: 0, reached: 0 }; let last = null; G.missions.cancel(); G.setMode('explore'); G.explore.flying = true; G.cam.pos = [places[0][0], height, places[0][1]];
  G.input.script((i) => {
    const p = G.cam.pos, goal = places[Math.min(fly.reached, places.length - 1)], d = Math.hypot(goal[0] - p[0], goal[1] - p[2]); if (d < 60 && fly.reached < places.length) fly.reached++;
    if (last) fly.way += Math.hypot(p[0] - last[0], p[2] - last[1]); last = [p[0], p[2]];
    G.cam.yaw = Math.atan2(goal[0] - p[0], p[2] - goal[1]); G.cam.pitch = 0; p[1] = height; G.explore.speed = speed / 2.8; i.fingers.move = [0, fly.reached < places.length ? 1 : 0];      // explore.js flies faster the higher he is
  });
}

const minute = (name, start) => (_, i) => ({ name: name + (i + 1), seconds: 60, settle: i === 0, js: i ? undefined : start, after: `(${numbers})()`, shots: [60] });
const rides = Array.from({ length: RIDE }, minute('ride', `(${pilot})(${JSON.stringify(PLACES)}, ${JSON.stringify(START)})`));
const flights = Array.from({ length: FLY }, minute('flight', `(${flight})(${JSON.stringify(TOUR)}, ${HEIGHT}, ${SPEED})`));
export default { ticket: 'skate', scenes: [...rides, ...flights] };
