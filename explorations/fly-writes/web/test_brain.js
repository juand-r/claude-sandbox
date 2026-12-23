// node web/test_brain.js web/brain.json web/check.json
// Runs brain.js on the check text and compares with the numpy run of the exported weights.
const fs = require("fs");
const { parseBrain, Runner, logSoftmax } = require("./brain.js");
const [file, checkFile] = process.argv.slice(2);
const doc = JSON.parse(fs.readFileSync(file, "utf8"));
const buf = require("zlib").gunzipSync(Buffer.from(doc.parts.join(""), "base64"));
const brain = parseBrain(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
const check = JSON.parse(fs.readFileSync(checkFile, "utf8"));
const r = new Runner(brain);
let z = r.step(brain.meta.bos), worst = 0, bits = 0;
const t0 = Date.now();
[...check.text].forEach((ch, t) => {
  const c = brain.index.get(ch), lp = logSoftmax(z)[c];
  worst = Math.max(worst, Math.abs(lp - check.logp[t]));
  bits -= lp / Math.log(2);
  z = r.step(c);
});
const ms = (Date.now() - t0) / check.text.length;
console.log(`bits/char ${(bits / check.text.length).toFixed(4)}, max |log p difference| vs numpy ${worst.toExponential(2)}, ${ms.toFixed(1)} ms per character`);
if (!(worst < 1e-3)) { console.error("MISMATCH"); process.exit(1); }
