// Reads the library of people for the tests, or gives null when it has not been built.
import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import { fileURLToPath } from 'url';
import { parse } from '../web/src/core/container.js';

const FILES = [process.env.DATA_DIR && path.join(process.env.DATA_DIR, 'people/people.bin'), fileURLToPath(new URL('../web/data/people/people.bin', import.meta.url)), '/home/user/claude-sandbox/explorations/budapest-skate/web/data/people/people.bin'].filter(Boolean);
export function openLibrary() {
  const file = FILES.find((f) => fs.existsSync(f)); if (!file) return null;
  const b = zlib.gunzipSync(fs.readFileSync(file)), n = b.readUInt32LE(4); return { ...JSON.parse(b.subarray(8, 8 + n).toString()), file, arrays: () => parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)).arrays };
}
