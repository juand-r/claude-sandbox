// Loads and unpacks the files of the things near the camera (n_<rx>_<rn>.bin), so that the game does not stop for it.
import { load } from '../core/container.js';

self.onmessage = async ({ data: { key, url } }) => {
  try { const { meta, arrays } = await load(url); self.postMessage({ key, meta, arrays }, [...new Set(Object.values(arrays).map((a) => a.buffer))]); } catch (e) { self.postMessage({ key, error: String(e?.stack ?? e) }); }
};
