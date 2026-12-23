// The files of the rules: districts, places of respect, tasks.  Made by pipeline/pack_game.py.
const FILES = './data/game/';

export async function loadGame(name) {
  const r = await fetch(`${FILES}${name}.json`);
  if (!r.ok) throw new Error(`data/game/${name}.json: ${r.status}`);
  return r.json();
}
