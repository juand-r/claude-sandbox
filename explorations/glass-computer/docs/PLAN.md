# Plan

Goal: a playable page of a complete computer that can be zoomed from the game to
single transistors, that answers why a pixel is lit, and a short report. Start
2026-12-23 01:30 UTC, end 2026-12-24 01:30 UTC.

Everything is built against `docs/ARCHITECTURE.md`. Notes on what failed and what
changed go to `docs/NOTES.md`.

## Stages

- [x] Tools, measurements that decide the design (browser speed for gate code)
- [x] Contract: architecture, cell library, memory schematics
- [x] Prior-work search (`docs/prior_work.md`). Result: the zoom exists already; the
      tested chain of causes was not found. See `docs/NOTES.md`, 02:30.
- [ ] Wave 1, parts that can be built side by side
  - [ ] Engine E (instruction emulator), checked against QEMU and the RISC-V tests
  - [ ] Gate netlist and engine G; formal proof against an independent description
  - [ ] Pane compiler; then the game
  - [ ] Engine T (transistor-level simulator)
  - [ ] Layout: rules and checks, standard cells, program memory, RAM
  - [ ] Placement and routing
  - [ ] Page: renderer and camera on stand-in data
- [ ] First whole: the game on engine G in the page, with whatever layout exists.
      Publish a private version as soon as it plays.
- [ ] Wave 2
  - [ ] Whole chip layout, design rules clean, layout equals schematic
  - [ ] Transistors extracted from the layout play the game, compared with G
  - [ ] Slow motion from engine T in the page
  - [ ] Why engine and its checks; camera tour of an answer
  - [ ] The screen by cause: every pixel coloured by the responsible key press
  - [ ] Two worlds on one chip: with and without one key press
  - [ ] Lesion experiment for the report (`docs/NOTES.md`, 02:45)
  - [ ] Editing the program in the page
- [ ] Wave 3
  - [ ] Guided dive, sound, phone layout, polish
  - [ ] Review by fresh eyes: correctness, claims, usability
- [ ] Report as PDF, README, final checks, publish

## If time runs short

Cut in this order: program editing, sound, 3D tilt, timing-accurate delays. Not
negotiable: the why answers with their tests, the transistors on the page are the
ones that were checked, and every claim in the report has a check behind it.
