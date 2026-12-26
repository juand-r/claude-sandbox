// The files of the rules: districts, places of respect, tasks.  Made by pipeline/pack_game.py.
import { getFile } from '../core/net.js';

const FILES = './data/game/';

export const loadGame = (name) => getFile(`${FILES}${name}.json`, (r) => r.json());
