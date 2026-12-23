// Work of the pencil drawing that takes too long for the main thread: patterns at the start, edges of the houses of each region.
import { buildingLines } from './pencil_lines.js';
import { grainTexture, leafTexture } from './pencil_marks.js';

onmessage = ({ data }) => {
  if (data.key) { const r = buildingLines(data); postMessage({ key: data.key, ...r }, [r.data.buffer]); return; }
  const grain = grainTexture(), leaves = leafTexture(); postMessage({ grain, leaves }, [grain.buffer, leaves.buffer]);
};
