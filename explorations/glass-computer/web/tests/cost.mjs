// What one frame costs: draw calls, rectangles, and how often a pixel is painted.
//
//   node web/tests/cost.mjs [standin|build] [width height]      prints the views one by one
//
// There is no graphics card here to measure time with, so the tests bound these numbers.
// A second renderer draws the same views with shaders that write a one for every fragment
// and add them up. Its picture is the number of times each pixel has been painted.
import { open } from "./browser.mjs";

/** Middles of the views: a place of places.js, or a point of the chip. */
const VIEWS = [{ whole: true }, { area: "processor" }, { unit: "adder", bit: 5 }, { unit: "regs", bit: 16 }, { area: "programMemory" }, { instruction: 100 }, { pixel: [60, 140] }, { area: "working" }, { area: "tables" }];
const CLOSER = 1.45, CLOSEST = 200;                  // factor from one zoom to the next, and the last one in pixels per lambda

/** [{ place, z, draws, instances, layers }] for a window of the given size. */
export const cost = (page, width, height) => page.evaluate(([views, width, height, CLOSER, CLOSEST]) => {
  const { renderer, camera, places, data, machine } = glass, canvas = document.createElement("canvas"), out = [];
  const context = canvas.getContext.bind(canvas);
  canvas.getContext = (...options) => {
    const gl = context(...options), source = gl.shaderSource.bind(gl), blend = gl.blendFunc.bind(gl);
    gl.shaderSource = (shader, text) => source(shader, text.includes("out vec4 color;") ? `${text.replace("void main()", "void paint()")}\nvoid main() { paint(); color = vec4(1.0); }` : text);
    gl.blendFunc = () => blend(gl.ONE, gl.ONE);
    return gl;
  };
  const counter = new renderer.constructor(canvas, data.chip), { gl } = counter, before = [camera.width, camera.height, camera.inset];
  if (!counter.hdr) throw new Error("Counting needs textures with half floats");
  counter.setRom(machine.engine.rom, machine.engine.tables);
  counter.setValues(machine.bytes);
  counter.resize(width, height, 0.25);               // a sixteenth of the pixels is enough for an average
  camera.stop();
  camera.resize(width, height, { left: 0, right: 0, top: 0, bottom: 0 });
  const [w, h] = [canvas.width, canvas.height], sum = new Float32Array(4 * w * h);
  for (const place of views) {
    const [x0, y0, x1, y1] = places.resolve(place);
    for (let z = camera.minZ; z < CLOSEST; z *= CLOSER) {
      Object.assign(camera, { x: (x0 + x1) / 2, y: (y0 + y1) / 2, z });
      camera.keepInside();
      counter.draw(camera);
      gl.bindFramebuffer(gl.FRAMEBUFFER, counter.scene.fb);
      gl.readPixels(0, 0, w, h, gl.RGBA, gl.FLOAT, sum);
      let layers = 0;
      for (let i = 0; i < sum.length; i += 4) layers += sum[i];
      out.push({ place: Object.values(place).join(" "), z, ...counter.stats, layers: layers / (w * h) });
    }
  }
  camera.resize(...before);
  gl.getExtension("WEBGL_lose_context").loseContext();
  return out;
}, [VIEWS, width, height, CLOSER, CLOSEST]);

/** The largest value of each number in a list of views. */
export const most = (list) => Object.fromEntries(["draws", "instances", "layers"].map((k) => [k, Math.max(...list.map((v) => v[k]))]));

if (import.meta.filename === process.argv[1]) {
  const [which = "standin", width = "1400", height = "900"] = process.argv.slice(2), p = await open({ which });
  const list = await cost(p.page, +width, +height);
  for (const v of list) console.log(`${v.place.padEnd(16)} ${v.z.toFixed(3).padStart(8)} px per lambda ${String(v.draws).padStart(5)} draws ${String(v.instances).padStart(8)} rectangles ${v.layers.toFixed(1).padStart(6)} layers`);
  console.log(most(list), p.errors);
  await p.close();
}
