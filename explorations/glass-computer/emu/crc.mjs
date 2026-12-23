// CRC-32 for recorded runs (docs/ARCHITECTURE.md, section 7.6).
//
// This is the common CRC-32 of zlib, PNG and Ethernet: polynomial 0x04C11DB7
// processed lowest bit first (so 0xEDB88320), start value and final XOR
// 0xFFFFFFFF. Python's zlib.crc32 gives the same numbers.

const POLYNOMIAL = 0xEDB88320;

// TABLE[b] is the CRC register after shifting out the byte b.
const TABLE = new Int32Array(256);
for (let b = 0; b < 256; b++) {
  let r = b;
  for (let i = 0; i < 8; i++) r = r & 1 ? (r >>> 1) ^ POLYNOMIAL : r >>> 1;
  TABLE[b] = r;
}

/** CRC-32 of a typed array's bytes in address order, as an unsigned number.
 *  To go on where an earlier call stopped, pass its result as `previous`. */
export function crc32(array, previous = 0) {
  const bytes = new Uint8Array(array.buffer, array.byteOffset, array.byteLength);
  let r = ~previous;
  for (let i = 0; i < bytes.length; i++) r = TABLE[(r ^ bytes[i]) & 0xFF] ^ (r >>> 8);
  return ~r >>> 0;
}
