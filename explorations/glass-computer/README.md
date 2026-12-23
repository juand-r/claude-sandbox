# Glass: a computer you can see all the way through

One web page that shows one complete computer, drawn as a single chip, while it runs a falling-blocks game. You can
play the game, zoom from its picture down to single transistors, and click on any pixel to ask why it is lit. The page
goes back over the program's steps to the key press behind it, and tests every step by running the machine again
without it.

The processor, the drawing of the chip, the language, its compiler, the game and the simulators were all made here, in
one day (23 December 2026). `docs/report/report.pdf` tells what was built, how it was checked and what it showed.

## Look at it

    dist/index.html                                  the finished page, one file. Open it in a browser

It needs WebGL2, and no network. Keys: arrows, space and Enter. Everything else is on the page.

## Build it

The first line is needed once. The others are in the order in which the parts need each other.

    apt-get install g++ clang lld yosys yosys-abc cadical iverilog ngspice qemu-user gcc-riscv64-unknown-elf llvm texlive-latex-extra
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    ./build.sh                                       everything, from the gates to the page: about 25 minutes
    node check.mjs                                   the checks of the report, results in results/checks.json
    docs/report/build.sh                             the report

## Where is what

| folder | what |
|---|---|
| `docs/` | `ARCHITECTURE.md` is the contract between the parts, `WHY.md` defines the answers, `PAGE.md` the page, `NOTES.md` is the diary, `prior_work.md` what existed before |
| `hw/` | the circuit, as programs that put 3698 gates together, and the fast simulator made from it |
| `formal/` | the proof that the circuit does what the instruction manual says |
| `emu/` | the instruction simulator: reference, and the way back in time |
| `tsim/` | the transistor simulator |
| `layout/` | the drawing: design rules, cells, memories, whole chip, and the checks |
| `pnr/` | places the gates and finds a way for every wire |
| `lang/`, `game/` | the language Pane, its compiler, the game, and a program that plays it |
| `why/` | the answers, the screen by cause, the two worlds |
| `web/` | the page |
| `experiments/`, `results/` | the experiments of the report, and the numbers of all checks |
| `tests/` | tests, one folder for each part |

Each folder has its own README.

## What to know before you believe it

- The chip was never made, and its screen could not shine. `docs/report/report.pdf` has a section on what is not real.
- Zooming from a game down to a transistor has been done before. `docs/prior_work.md` names the works. What we did
  not find in 191 searches is an answer that goes from a pixel over many instructions back to a key press, through
  gates and transistors, with every step tested.
