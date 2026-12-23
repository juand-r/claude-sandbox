// Runs a program under qemu-riscv32, an independent emulator, with program,
// tables and RAM at the same addresses as in our machine.

import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { encode } from "../../emu/disasm.mjs";

const folder = mkdtempSync(join(tmpdir(), "glass-qemu-"));
process.on("exit", () => rmSync(folder, { recursive: true }));

const HARNESS = 0x8000, TABLE = 0x10000, RAM = 0x20000, REGISTERS = 0x30000;
const EXECUTE = 1, WRITE = 2, READ = 4;           // segment flags in an ELF file
const ECALL = 0x00000073, EBREAK = 0x00100073;

// Guest address 0 cannot be mapped at host address 0, so shift the whole guest.
const GUEST_BASE = "0x100000000";

/** Assembles a file of this folder for address HARNESS. Returns its bytes and
 *  the addresses of its global symbols. */
function assembleFile(name) {
  const source = fileURLToPath(new URL(name, import.meta.url));
  const [object, elf, binary] = ["harness.o", "harness.elf", "harness.bin"].map(file => join(folder, file));
  const tool = (tool, ...args) => execFileSync(`riscv64-unknown-elf-${tool}`, args, { encoding: "utf8" });
  tool("as", "-march=rv32i", "-mabi=ilp32", source, "-o", object);
  tool("ld", "-m", "elf32lriscv", `-Ttext=0x${HARNESS.toString(16)}`, object, "-o", elf);
  tool("objcopy", "-O", "binary", elf, binary);
  const symbols = Object.fromEntries([...tool("nm", elf).matchAll(/^(\w+) T (\w+)$/gm)].map(([, address, symbol]) => [symbol, parseInt(address, 16)]));
  return { bytes: readFileSync(binary), symbols };
}

const harness = assembleFile("qemu-harness.s"), illegalHarness = assembleFile("qemu-illegal.s");

/** An ELF file with the given [address, bytes, flags] segments. */
function elfFile(entry, segments) {
  const PAGE = 0x1000, HEADER = 52, PROGRAM_HEADER = 32;
  const ET_EXEC = 2, EM_RISCV = 243, PT_LOAD = 1;
  const chunks = [Buffer.alloc(PAGE)];
  const head = chunks[0];
  head.write("\x7fELF\x01\x01\x01", "latin1");                    // 32 bit, little-endian, version 1
  head.writeUInt16LE(ET_EXEC, 16);
  head.writeUInt16LE(EM_RISCV, 18);
  head.writeUInt32LE(1, 20);
  head.writeUInt32LE(entry, 24);
  head.writeUInt32LE(HEADER, 28);                                 // where the program headers are
  head.writeUInt16LE(HEADER, 40);
  head.writeUInt16LE(PROGRAM_HEADER, 42);
  head.writeUInt16LE(segments.length, 44);
  let offset = PAGE;
  segments.forEach(([address, bytes, flags], i) => {
    const fields = [PT_LOAD, offset, address, address, bytes.length, bytes.length, flags, PAGE];
    fields.forEach((v, j) => head.writeUInt32LE(v, HEADER + PROGRAM_HEADER * i + 4 * j));
    const size = Math.ceil(bytes.length / PAGE) * PAGE;
    chunks.push(Buffer.concat([bytes, Buffer.alloc(size - bytes.length)]));
    offset += size;
  });
  return Buffer.concat(chunks);
}

const bytesOf = words => Buffer.from(Uint32Array.from(words).buffer);

/** Runs a program from address 0 to its (only) ecall. regs and ram are the
 *  contents at the start. Returns the contents at the end, and with
 *  { trace: true } also pc and x0 to x15 before every instruction. */
export function runOnQemu({ rom, tables, regs, ram }, { trace = false } = {}) {
  const end = rom.indexOf(ECALL);
  const program = [...rom];
  program[end] = encode("jal", { rd: 0, imm: harness.symbols.done - 4 * end });
  const file = join(folder, "program.elf"), log = join(folder, "trace.log");
  writeFileSync(file, elfFile(HARNESS, [
    [0, bytesOf(program), READ + EXECUTE],
    [HARNESS, harness.bytes, READ + EXECUTE],
    [TABLE, bytesOf(tables), READ],
    [RAM, bytesOf(ram), READ + WRITE],
    [REGISTERS, bytesOf(regs), READ + WRITE],
  ]), { mode: 0o755 });                                           // QEMU refuses a file that is not executable
  const logging = trace ? ["-one-insn-per-tb", "-d", "cpu,nochain", "-D", log] : [];
  const out = execFileSync("qemu-riscv32", ["-B", GUEST_BASE, ...logging, file]);
  const words = new Uint32Array(out.buffer.slice(out.byteOffset, out.byteOffset + out.length));
  const result = { regs: words.slice(0, 16), ram: words.slice(16) };
  if (trace) result.trace = parseLog(readFileSync(log, "latin1"));
  return result;
}

/** Reads QEMU's register dumps, those from inside the program only. */
function parseLog(text) {
  const steps = [];
  for (const dump of text.split(/^ pc +/m).slice(1)) {
    const pc = parseInt(dump.slice(0, 8), 16);
    if (pc >= HARNESS) continue;
    const regs = [...dump.matchAll(/ x(\d+)\/\S+ +([0-9a-f]{8})/g)].slice(0, 16).map(([, n, v], i) => {
      if (Number(n) !== i) throw new Error("cannot read the register dump of QEMU");
      return parseInt(v, 16);
    });
    steps.push({ pc, regs });
  }
  return steps;
}

// Everything that QEMU can do beyond RV32I is switched off.
const EXTENSIONS = ["m", "a", "f", "d", "c", "zifencei", "zicsr", "zba", "zbb", "zbc", "zbs", "zfa", "zawrs"];

/** True if QEMU, as a plain RV32I processor, refuses every one of these words
 *  as an illegal instruction. */
export function allIllegalOnQemu(words) {
  const LIST = 0x100000, COUNT = 0x30000;         // as in qemu-illegal.s
  const file = join(folder, "illegal.elf");
  writeFileSync(file, elfFile(HARNESS, [
    [HARNESS, illegalHarness.bytes, READ + EXECUTE],
    [COUNT, bytesOf([words.length]), READ],
    [LIST, bytesOf(words.flatMap(word => [word, EBREAK])), READ + EXECUTE],
  ]), { mode: 0o755 });
  const { status } = spawnSync("qemu-riscv32", ["-cpu", ["rv32", ...EXTENSIONS.map(x => `${x}=false`)].join(","), file]);
  return status === 0;
}
