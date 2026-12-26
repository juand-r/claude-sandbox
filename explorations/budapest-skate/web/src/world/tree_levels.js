// How far the levels of detail of the trees reach, frame by frame (trees.js).
import { clamp } from '../core/math.js';

// In flight over a wood the triangles in view change from frame to frame, and so does the size of the inner picture.  If the distances of the levels followed at once, they would go to and fro,
// and all trees near them would waver between two shapes.  So the distances rest as long as the triangles stay within SLACK of the budget and the picture within CALM of its size, and then go slowly.
export const LEAST = 0.25;                                         // the distances never shrink below this share
export const SLACK = [0.78, 1.0], AIM = 0.9;                       // shares of the budget between which nothing happens, and at which a change ends
const CALM = 0.08;                                                 // share of the size of the picture
const PACE = { less: 0.25, more: 0.06, size: 0.1 }, TOO_MANY = 1.4;  // changes by these shares a second; beyond so many times the budget at once

// One step of the share `tight` of the distances.  over: triangles in view / budget; dt: seconds since the last frame; goal: where a change that has begun ends, or 0 -> [tight, goal]
export function steady(tight, goal, over, dt) {
  if (over > TOO_MANY) return [Math.max(LEAST, tight * Math.max(0.6, Math.sqrt(AIM / over))), 0];
  if (over > SLACK[1] || over < SLACK[0] && tight < 1) goal = clamp(tight * Math.sqrt(AIM / Math.max(over, 0.05)), LEAST, 1);
  if (!goal) return [tight, 0];
  const next = goal < tight ? Math.max(goal, tight * (1 - PACE.less * dt)) : Math.min(goal, tight * (1 + PACE.more * dt)); return [next, next === goal ? 0 : goal];
}
// The size of the picture that counts for the levels: it follows the real one slowly, and only when that has moved away by more than CALM.
export function calmSize(size, going, real, dt) {
  const off = Math.abs(real / size - 1); if (!going && off < CALM) return [size, false];
  const step = size * Math.max(PACE.size, off * 2) * dt, next = clamp(real, size - step, size + step); return [next, next !== real];
}
