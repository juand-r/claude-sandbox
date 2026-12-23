// Builds the official RISC-V tests (rv32ui) as program images for the Glass
// computer: build/riscv-tests/<name>.json with "name", "rom" and "tables".
// Any engine can run them: a test has passed when the machine has halted
// without a fault and a0 is 0 and gp is 1. The ELF file next to each image is
// for riscv64-unknown-elf-objdump -d, to look at a test that fails.
//
//   node tests/emu/riscv-tests/build.mjs
//
// Needs riscv64-unknown-elf-gcc, and curl for the first run.

import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const COMMIT = "d11abcf43810c3f3abcb3e033d4b7de165cd07e7";                          // master on 23 December 2026
const URL_OF_COMMIT = `https://codeload.github.com/riscv-software-src/riscv-tests/tar.gz/${COMMIT}`;
// SHA-256 over the files used here, in alphabetical order.
const EXPECTED_HASH = "3657d9fdf8ee0ff2f86e794e32787f1d17fbb150dce0fa6219bd67512f748d9b";

// Tests that cannot work on this machine, and why.
export const NOT_APPLICABLE = {
  fence_i: "stores instructions and runs them; our program memory is read-only and fence.i is not in RV32E",
  ma_data: "wants misaligned loads and stores to work; ours are faults, which the specification allows",
};

const here = fileURLToPath(new URL(".", import.meta.url));
const out = fileURLToPath(new URL("../../../build/riscv-tests/", import.meta.url));
const archive = `${out}source.tar.gz`;

/** Unpacks the official tests into the folder `work` and returns where they are.
 *  Downloads them if this has not been done yet. */
function unpackSource(work) {
  if (!existsSync(archive)) {
    execFileSync("curl", ["-sSfL", "-o", `${work}download`, URL_OF_COMMIT]);
    renameSync(`${work}download`, archive);
  }
  const source = `${work}source/`;
  mkdirSync(source);
  execFileSync("tar", ["-xzf", archive, "-C", source, "--strip-components=1"]);
  const files = ["isa/macros/scalar/test_macros.h"];
  for (const folder of ["isa/rv32ui", "isa/rv64ui"]) files.push(...readdirSync(source + folder).map(name => `${folder}/${name}`));
  const hash = createHash("sha256");
  for (const file of files.sort()) hash.update(readFileSync(source + file));
  const found = hash.digest("hex");
  if (found !== EXPECTED_HASH) throw new Error(`the tests in ${archive} are not the expected ones: SHA-256 ${found}`);
  return source;
}

const wordsOf = bytes => Array.from({ length: Math.ceil(bytes.length / 4) }, (_, i) => Buffer.concat([bytes, Buffer.alloc(3)]).readUInt32LE(4 * i));

function build(name, source, work) {
  const elf = `${work}${name}.elf`, json = `${work}${name}.json`, binary = `${work}section.bin`;
  execFileSync("riscv64-unknown-elf-gcc", [
    "-march=rv32e", "-mabi=ilp32e", "-mcmodel=medany", "-static", "-nostdlib", "-nostartfiles",
    "-Wl,--no-relax",                             // otherwise the linker replaces auipc by lui
    `-I${here}`, `-I${source}isa/macros/scalar`, `-T${here}link.ld`, `${source}isa/rv32ui/${name}.S`, "-o", elf,
  ]);
  const section = which => {
    execFileSync("riscv64-unknown-elf-objcopy", ["-O", "binary", "-j", which, elf, binary]);
    return wordsOf(readFileSync(binary));
  };
  const image = { name, rom: section(".text"), tables: section(".data") };
  writeFileSync(json, JSON.stringify(image));
  renameSync(elf, `${out}${name}.elf`);
  renameSync(json, `${out}${name}.json`);
  return image;
}

/** Builds all tests that apply and returns their images.
 *
 *  tests/hw builds them too, and often at the same moment. So every build works
 *  in a folder of its own and moves only finished files to their place. */
export function buildAll() {
  mkdirSync(out, { recursive: true });
  const work = mkdtempSync(`${out}work-`) + "/";
  try {
    const source = unpackSource(work);
    const names = readdirSync(`${source}isa/rv32ui`).filter(file => file.endsWith(".S")).map(file => file.slice(0, -2));
    return names.filter(name => !(name in NOT_APPLICABLE)).map(name => build(name, source, work));
  } finally {
    rmSync(work, { recursive: true });
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  for (const { name, rom, tables } of buildAll()) console.log(`${name.padEnd(8)} ${rom.length} instructions, ${tables.length} words of data`);
}
