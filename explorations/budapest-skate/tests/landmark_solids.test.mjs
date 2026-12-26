// node --test tests/landmark_solids.test.mjs   Runs tests/landmark_solids.py, which compares the collision meshes of all landmarks with what one sees (about two minutes).
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const PYTHON = '/home/user/budapest-raw/venv/bin/python', here = (p) => fileURLToPath(new URL(p, import.meta.url));

test('one meets the walls that one sees, and no others', { skip: !fs.existsSync(here('../web/data/landmarks')) && 'no landmarks here (web/data/landmarks)' }, () => {
  const r = spawnSync(PYTHON, [here('landmark_solids.py')], { encoding: 'utf8' });
  assert.equal(r.status, 0, `${r.error ?? ''}${r.stdout}${r.stderr}`);
});
