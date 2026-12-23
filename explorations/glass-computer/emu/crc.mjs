// CRC-32 for recorded runs (docs/ARCHITECTURE.md, section 7.6).
//
// This is the common CRC-32 of zlib, PNG and Ethernet: polynomial 0x04C11DB7
// processed lowest bit first (so 0xEDB88320), start value and final XOR
// 0xFFFFFFFF. Python's zlib.crc32 gives the same numbers.

const POLYNOMIAL = 0xEDB88320;

// TABLE[b] is the CRC register after shifting out the byte b, and
// TABLE[256 * k + b] after k more bytes of zeros. With these, four bytes can be
// done in one step, which is several times faster than one at a time.
const TABLE = new Int32Array(4 * 256);
for (let b = 0; b < 256; b++) {
  let r = b;
  for (let i = 0; i < 8; i++) r = r & 1 ? r >>> 1 ^ POLYNOMIAL : r >>> 1;
  TABLE[b] = r;
}
for (let i = 256; i < TABLE.length; i++) TABLE[i] = TABLE[i - 256] >>> 8 ^ TABLE[TABLE[i - 256] & 0xFF];

/** CRC-32 of a typed array's bytes in address order, as an unsigned number.
 *  To go on where an earlier call stopped, pass its result as `previous`. */
export function crc32(array, previous = 0) {
  const { buffer, byteOffset, byteLength } = array;
  const words = byteOffset % 4 === 0 ? new Int32Array(buffer, byteOffset, byteLength >>> 2) : [];
  let r = ~previous;
  for (let i = 0; i < words.length; i++) {
    r ^= words[i];                               // the first byte is the lowest: little-endian host
    r = TABLE[768 + (r & 0xFF)] ^ TABLE[512 + (r >>> 8 & 0xFF)] ^ TABLE[256 + (r >>> 16 & 0xFF)] ^ TABLE[r >>> 24];
  }
  const rest = new Uint8Array(buffer, byteOffset + 4 * words.length, byteLength - 4 * words.length);
  for (let i = 0; i < rest.length; i++) r = TABLE[(r ^ rest[i]) & 0xFF] ^ r >>> 8;
  return ~r >>> 0;
}
