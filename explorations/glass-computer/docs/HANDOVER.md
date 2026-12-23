# Where the work stopped

Paused on 23 December 2026, 06:52 UTC, at the request of the person it is made for, to save tokens. All workers were interrupted in
the middle of their tasks. This note is for whoever goes on. `docs/NOTES.md` is the diary, `docs/PLAN.md` the plan.

## What works now

- The page: `node web/build.mjs` makes one file of 4.9 MB. It starts without errors, plays the final game and shows the real
  drawing. 21 browser tests of the answers and the two worlds pass. Of `web/tests/page.test.mjs` 9 passed and none failed before
  the time limit cut it off; the rest did not run. The other tests of the page were not run after the interruption.
- The chip with the final game in its program memory: no violation of the design rules among 6,026,151 rectangles, equal
  to the circuit in two comparisons, and the page shows exactly this drawing (`tests/chip/page_data.py ... --page`).
- Finished by their authors: circuit, proof, instruction simulator, transistor simulator, compiler, game, core of the page.

## What was interrupted

| part | state |
|---|---|
| standard cells (`layout/stdcells*.py`) | clean in the last chip. The author was still looking for better orders of transistors, and `stdcells_plans.py` changed at 06:42, after that chip. Run `tests/layout` first |
| place and route (`pnr/`) | works. The author was testing `place.py`, last change 06:50 |
| whole chip (`layout/chip.py`, `extract.py`) | works. The extracted transistors were playing the recorded games; no result yet. Then a second opinion was planned |
| answers (`why/`) | work. Open: the nine findings in `why/REQUESTS.md`, the independent test, `docs/why_results.md` |
| page (`web/`) | all five parts are there, also "Compute every transistor" and "Break a gate". Open: `web/REQUESTS.md`, three critics, a finishing pass. An idea that was begun and taken back: packing the page's data tighter |

## What was not begun

- The second round, `docs/SECOND_ROUND.md`: change the program in the page.
- The experiments with the final game. `break_every_gate.mjs long PART 4`: a sixth of all faults was done, in `build/lesions`, which is not in git. It takes
  about an hour of machine time with two parts at once. Then `flip_named_gates`, `without_each_press`, `growth_of_a_difference`.
- A look at the tightest race of the chip (latches of the registers) with the delays of the drawing.
- `node check.mjs` with all checks, `results/checks.json` as final, `results/speed.json`. The entry for the answers is missing in `check.mjs`.
- The report: every red place in `docs/report/report.tex`.

## How to go on

`build/` is not in git. If it is gone, `./build.sh` makes everything again (25 minutes, no tokens). It needs `build/cmos25_level49.txt` only for the
SPICE comparisons of `tests/tsim`; its address is at the top of `tests/tsim/spice.py`.

`docs/handover/` has the scripts with the tasks of the workers who were interrupted. The tasks of the critics and of the finishing pass in
`glass-page.js`, and of the testers in `glass-why.js` and `glass-assembly.js`, have not been used yet.

The cheapest way to a finished whole, in this order: `web/REQUESTS.md` and `why/REQUESTS.md`; one critic instead of three and one
finishing pass; the experiments and `check.mjs`, which cost machine time but few tokens; the report. The second round can be left out.
