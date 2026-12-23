// Six pictures of a game that the demo player plays: the title, a game, two full rows, the
// rest coming down, a pause, and the end.
//
//   node tests/game/moments.mjs tests/game/shots/panes.png [SEED]

import { writeFileSync } from "node:fs";
import { Autopilot } from "../../game/autopilot.mjs";
import { compileGame, KEY, Player, sheet } from "./play.mjs";
import { ENDED } from "./model.mjs";

const [out, seed = "3"] = process.argv.slice(2);
if (!out) throw new Error("usage: node tests/game/moments.mjs OUT.png [SEED]");
const image = compileGame(), player = new Player(image), pilot = new Autopilot(image, { seed: Number(seed) });
const MOST_TICKS = 20_000;
let ticksOfFlash = 0;

/** Lets the demo player play until `isIt` is true, and takes a picture. */
function until(isIt) {
  for (let i = 0; i < MOST_TICKS; i++) {
    player.round(pilot.keys(player.machine.ram));
    ticksOfFlash = player.get("flash") ? ticksOfFlash + 1 : 0;
    if (isIt()) return player.screen();
  }
  throw new Error("this moment does not come. Try another seed");
}
const fullRows = () => player.get("full").reduce((sum, full) => sum + full, 0);

const shots = [player.screen()];
shots.push(until(() => player.get("lines") >= 6 && player.get("row") === 6));
shots.push(until(() => ticksOfFlash === 5 && fullRows() >= 2));
shots.push(until(() => ticksOfFlash === 17));
until(() => ticksOfFlash === 0 && player.get("row") === 3);
const press = key => { player.round(key); player.round(); };
press(KEY.start);
shots.push(player.screen());
press(KEY.start);
while (player.get("mode") !== ENDED) for (const key of [KEY.left, KEY.right, KEY.drop]) press(key);
shots.push(player.screen());

writeFileSync(out, sheet(shots, { columns: 3 }));
