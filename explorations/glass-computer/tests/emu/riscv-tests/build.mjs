// Builds the official RISC-V tests (rv32ui) as program images for the Glass
// computer: build/riscv-tests/<name>.json with "name", "rom" and "tables".
// Any engine can run them: a test has passed when the machine has halted
// without a fault and a0 is 0 and gp is 1.
//
//   node tests/emu/riscv-tests/build.mjs
//
// Needs riscv64-unknown-elf-gcc, and curl for the first run.

import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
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
const source = `${out}source/`;

function download() {
  if (existsSync(`${source}isa`)) return;
  mkdirSync(source, { recursive: true });
  execFileSync("curl", ["-sSfL", "-o", `${out}source.tar.gz`, URL_OF_COMMIT]);
  execFileSync("tar", ["-xzf", `${out}source.tar.gz`, "-C", source, "--strip-components=1"]);
}

function checkSource() {
  const files = ["isa/macros/scalar/test_macros.h"];
  for (const folder of ["isa/rv32ui", "isa/rv64ui"]) files.push(...readdirSync(source + folder).map(name => `${folder}/${name}`));
  const hash = createHash("sha256");
  for (const file of files.sort()) hash.update(readFileSync(source + file));
  const found = hash.digest("hex");
  if (found !== EXPECTED_HASH) throw new Error(`the downloaded tests are not the expected ones: SHA-256 ${found}`);
}

const wordsOf = bytes => Array.from({ length: Math.ceil(bytes.length / 4) }, (_, i) => Buffer.concat([bytes, Buffer.alloc(3)]).readUInt32LE(4 * i));

function build(name) {
  const elf = `${out}${name}.elf`, binary = `${out}section.bin`;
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
  writeFileSync(`${out}${name}.json`, JSON.stringify(image));
  return image;
}

/** Builds all tests that apply and returns their images. */
export function buildAll() {
  download();
  checkSource();
  const names = readdirSync(`${source}isa/rv32ui`).filter(file => file.endsWith(".S")).map(file => file.slice(0, -2));
  return names.filter(name => !(name in NOT_APPLICABLE)).map(build);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  for (const { name, rom, tables } of buildAll()) console.log(`${name.padEnd(8)} ${rom.length} instructions, ${tables.length} words of data`);
}
