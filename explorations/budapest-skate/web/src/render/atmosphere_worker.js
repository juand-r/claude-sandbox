import { Atmosphere } from './atmosphere.js';
let air = null, haze = -1;
onmessage = ({ data }) => {
  if (Math.abs(haze - data.haze) > 0.01) { air = new Atmosphere(data.haze); haze = data.haze; }
  const { map, sh } = air.sky(data.elevation, data.W, data.H);
  postMessage({ map, sh, sun: air.sunColor(data.elevation), elevation: data.elevation }, [map.buffer]);
};
