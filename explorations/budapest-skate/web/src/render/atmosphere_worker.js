// The slow sums of the sky, off the main thread: colours of the sky for a height of the sun, and once at the start the noise of the clouds.
import { Atmosphere } from './atmosphere.js';
import { allNoise } from './cloud_noise.js';

let air = null, haze = -1;
const CLOUD = 1.8, ICE = 9;                                        // km: heights at which clouds are lit

onmessage = ({ data }) => {
  if (data.noise) { const n = allNoise(); postMessage(n, Object.values(n).map((a) => a.buffer)); return; }
  if (Math.abs(haze - data.haze) > 0.001) { air = new Atmosphere(data.haze); haze = data.haze; }
  const { map, sh } = air.sky(data.elevation, data.W, data.H), e = data.elevation, side = 0.012;   // clouds 75 km towards the sun see it this much higher
  postMessage({ map, sh, elevation: e, sun: air.sunColor(e), cloud: air.sunColor(e, CLOUD), cloudNear: air.sunColor(e + side, CLOUD), cloudFar: air.sunColor(e - side, CLOUD), ice: air.sunColor(e, ICE) }, [map.buffer]);
};
