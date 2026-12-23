# Working rules for everyone who builds a part of this

Read `docs/ARCHITECTURE.md` first. It is the contract.

## Machine

- Shared by several workers: 4 cores, 15 GB memory, no GPU. Use one core for
  anything that runs longer than a few seconds, two at most for a short burst.
  Never start more than one long job at a time. Use `nice -n 10` for long jobs.
- Keep checks and measurements to about a minute. If a reliable answer needs
  longer, split the work into independent parts, or run it in the background and
  carry on with something else.
- Do not weaken or skip a check to save time.
- Stop only processes you started, by their process id.
- Scratch files go to `/tmp/claude-0/s/546766729242/scratchpad/<your part>/`, not into the project.
- Python: `.venv/bin/python` (klayout, numpy, numba, pillow, pytest are
  installed). Node 22, clang with the wasm32 target, wasm-ld, wasm-opt, yosys,
  iverilog, ngspice, qemu-riscv32, riscv64-unknown-elf-gcc, cadical, z3 and
  pdflatex are installed. Playwright with Chromium is installed globally:
  `require('playwright')` works from any folder; for WebGL pass
  `--use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist`.

## Files

- Write only inside the folders your task names. If you need a change in someone
  else's file, say so in your final report instead of making it.
- Do not use git. The lead commits.
- `build/` holds generated files and is not in git. Every file there must be
  reproducible with a command that your report and your folder's code document.

## Code

- Small, plain, readable. Prefer one clear file over five. No frameworks.
- Comments say why, not what. Write for someone who has never seen the file.
- No silent fallbacks. If something is wrong, stop with a message that says what.
  No try/except or try/catch that hides an error.
- No magic numbers without a name or a comment.
- No model names, no personal details, no session links in any file.

## Tests

- Real tests that can fail. Say in the report what each test would catch.
- When you find a bug in your own work, add the test that would have caught it.
- Report what you ran, with the numbers it printed. If something is not finished
  or not verified, say so plainly.

## Writing

- Plain English, short sentences, no italics, no em dashes, no hype, no emojis.
- Facts from memory are not facts. Check encodings, formulas and quoted numbers
  against a source and name the source.
