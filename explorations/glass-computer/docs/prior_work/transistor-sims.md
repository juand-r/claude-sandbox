# Prior work: transistor-level and gate-level simulators you can look at, and zoomable chips

Notes from one search session on 2026-12-23. Everything here was opened or downloaded before it was written down. Each entry says what was read and how. "It does" holds facts with their location. "Mine" holds my own inference and is kept apart. Numbers marked "measured here" come from a headless Chrome with software rendering, so they are lower bounds, not fair speed tests.

## Answers to the two questions

### Does any of them show the program source, the machine code and the transistors in one continuous zoom?

Corrected in review, 23 December 2026: yes. The answer below said "not found", but the searches of this file missed two items that a second search turned up. Both are described in `zoom-interfaces.md`, section 4.

- From Gate to Game (October 2026) zooms without a cut from a pixel of a running game to the source line, the assembly and the machine word that drew it, then to the processor, the adder, one gate and one transistor. Its transistors are switches derived from the gates, and there is no chip layout.
- Nothing but NAND (December 2026) zooms from a game console into one placed and routed chip, with the program in assembly beside its rows, down to one transistor. It has no source language, and its transistors are drawn from the state of the gates.

The first answer, kept for the other items: not found in 30 web searches and 4 queries to the Hacker News search. That is weaker than saying it does not exist: all searches were in English, and the three closest items (Silicon, PC and the smolcpu simulator) all appeared within the last six weeks, so more may be on the way.

The nearest ones, each missing something different:

- Silicon (item 1): a live, continuous zoom from a whole CPU to the pins of a NAND gate, with a game written in its own language and compiled by its own compiler. It stops at gates. The screen and the program are outside the zoom.
- smolcpu simulator (item 3): program source, machine code and about 13,000 transistors extracted from a chip layout, all live on one page. They are panels beside the chip. Only the chip can be zoomed.
- PC (item 2): a RISC-V computer whose views go from the monitor to gates, transistors and voltages. The levels are pictures you click through, and only one addition is replayed at gate level.
- Silicon to Screen (item 9): a continuous zoom from input to transistor. It is an animation, nothing is computed.

### Does any of them simulate transistors from an extracted layout while a game is played?

Yes, several do, and all of them are far too slow for comfortable play.

- MetalNES (item 10) and VisualNES (item 12) run Nintendo game programs on netlists traced from photographs of the real chips. MetalNES shows the live layout and the TV picture at the same time, in separate windows.
- Cole Johnson (item 13) simulated dedicated video game chips (Pong and others) in a browser, with controls, live chip and video output on one page. His words in 2018: "Transistor level simulation unfortunately, is way too slow to be playable."
- Tiny Tapeout Explorer (item 4) extracts the transistors from the layout file inside the browser and shows the chip's VGA picture. It works on chips that are games. I ran it on a 2048 game chip.
- Jonas and Kording (item 14) ran three Atari games on the Visual6502 netlist and write that the simulator "is too slow to play the game for any reasonable duration" (page 16).

Khanin's kits (item 8) also run a game in an engine that computes every transistor, but from a schematic the learner draws, not from a layout, and with a ready-made part for the program memory.

## What this means for our project (all of this is my inference)

Nearly every single part of the project exists somewhere:

| Part of our project | Where it already exists |
|---|---|
| Continuous zoom from a game pixel through source line, machine word, processor and gate to one transistor | From Gate to Game (added in review) |
| One routed chip with processor, program and picture memory, zoomed while its game runs | Nothing but NAND (added in review) |
| Continuous live zoom from CPU to gates while a game runs | Silicon |
| Own processor, own language, own compiler, own game | Silicon |
| Own processor with transistors extracted from its layout, live in the browser | smolcpu simulator |
| Own placement and routing, live coloured layout, in the browser | FetLoom |
| Following one key press through every layer to the pixels | PC (forward only) |
| Asking where a value came from, back through writes | visual-cpu |
| Breaking a gate or part and watching the game or picture fail | Silicon, c64-hw-simulator, Jonas and Kording |
| Game running on transistors from an extracted layout | MetalNES, VisualNES, Cole Johnson, Tiny Tapeout Explorer |

What I did not find in any of them:

1. Corrected in review: this point was "the screen, the program source and the machine code inside the same zoom as the gates and transistors". From Gate to Game has it.
2. A question asked from a pixel ("why is this lit") and answered back to a key press. Added in review: From Gate to Game answers it for the one clock cycle in which the pixel was written, not further back.
3. An automatic check of each claimed cause by running the machine again without it.
4. A processor, its layout, its transistors extracted from that layout, and a compiled game, all in one page. Added in review: Nothing but NAND has the processor, the layout and the game, but the game is written in assembly and the transistors are not extracted.

Consequences for how the project should be described:

- Corrected in review: From Gate to Game and Nothing but NAND are closer than Silicon and must be cited first. Silicon must be cited too: "A game on a CPU you can zoom into" is its own headline, so that sentence cannot be our claim.
- The claim should rest on points 2 and 3. Write "we did not find", not "first".
- The page must say honestly which engine runs the game at any moment. At the switch-level speeds below, a game cannot run at full speed on transistors in a browser. Silicon already sets a good standard here: it says on the page what is computed and what is a sample.

## Overview table

"Layout" means a physical chip layout, not a drawing plan. "Live" means the picture shows computed values.

| Item | Live | Shows source / machine code | Gates | Transistors | Layout | Runs a game | Zoom |
|---|---|---|---|---|---|---|---|
| Silicon | yes | no / assembly per cycle | yes | no | no | yes, own | continuous, CPU to gate pins |
| PC | yes | no / disassembly | one adder | one NAND | no | no, calculator | click through levels |
| smolcpu simulator | yes | assembly / yes | no | yes, extracted | yes | no | inside the chip |
| Tiny Tapeout Explorer | yes | no / no | no | yes, extracted | yes | yes, game chips | inside the chip |
| FetLoom | yes | circuit source / no | as modules | yes, from netlist | yes, generated | no | inside the chip |
| SwitchLab | yes | assembler / disassembler, in a memory editor | yes | yes, schematic | no | on a fast interpreter | step by step |
| visual-cpu | yes | yes / yes | ALU bits, mul, div | no | no | no | pan and zoom canvas |
| Khanin kits | yes | assembly / not checked | yes | yes, schematic | no | yes, own | open a chip |
| Silicon to Screen | no | as pictures | as pictures | as pictures | no | no | continuous animation |
| MetalNES | yes | no / disassembler | no | yes, traced | yes | yes, NES programs | inside the chip window |

For the Khanin row I read the lessons and not the simulator itself.

## Speeds reported or measured

| Engine | What it runs | Speed | Source |
|---|---|---|---|
| Visual6502, Python | 6502 | about 55 half-clock steps per second | its FAQ |
| Visual6502, JavaScript | 6502 | "only a few hertz, limited by drawing the chip parts" | its FAQ |
| Plain JS / C# / C++ port / AprVisual | 6502 | 249 / 17,914 / 26,239 / 145,337 half-cycles per second | AprVisual README |
| Same four | 6800 | 149 / 12,582 / 17,137 / 89,233 | AprVisual README |
| Same four | Z80 | 166 / 12,255 / 18,452 / 62,491 | AprVisual README |
| AprVisual | whole NES | about 142,400 half-cycles per second, about 5.0 s per frame, about 302 times too slow | AprVisual README |
| perfect6502 | 6502 | 1/30 of a 1 MHz 6502 on a fast CPU of 2025 | its README |
| VisualNES | NES | about 1/1000 of real speed | its README |
| MetalNES | NES | "minutes per frame" | second-hand: press and user reports collected on AprVisual's comparison page |
| Jonas and Kording | 6502 plus TIA | 1000 processor clocks per second | page 18 |
| Tiny Tapeout Explorer | 2048 game chip, 56,964 transistors | about 900 pixel clocks per second, so roughly 460 s for one 800 x 525 frame | measured here |
| smolcpu simulator | own CPU, 13,086 transistors | about 3,900 to 5,950 clocks per second | measured here |
| FetLoom | 4004-like CPU, 24,052 transistors | 32 ticks in 12.4 s at the page's default setting, probably held back by drawing | measured here |
| SwitchLab | Z80 of about 5,100 gate chips | about 7 instructions per second | its ARCHITECTURE.md |
| Silicon | 2,603 NAND gates | about 205,000 cycles per second | its README |
| Silicon | same, with the scene drawn | 65,000 to 66,000 cycles per second | measured here |

Mine: in the browser, Silicon's gate engine is about 35 to 50 times faster than the transistor engine of the smolcpu simulator (205,000 against 3,900 to 5,950 clocks per second). The two processors differ, and so do the computers they were measured on, so this is a rough guide only. At about 5,000 clocks per second, a game frame that costs 50,000 clocks would take 10 seconds. The transistor engine is for slow motion and for answering questions, not for play.

---

# Part 1. Nearest to the whole project

## 1. Silicon

Reference: PauLopNun (GitHub name, real name not verified), 2026, "Silicon". Code https://github.com/PauLopNun/silicon , page https://paulopnun.github.io/silicon/ . 36 commits, 2026-11-12 to 2026-11-17.

Read: README, docs/ARCHITECTURE.md and decision records 0002, 0014, 0015, 0016 in full; docs/PROGRESS.md nearly in full; the first 60 lines or so of docs/LANGUAGE.md and docs/ISA.md. Page opened twice. The code itself was only searched for words, not read. Decision records 0001 and 0003 to 0013 were not read.

It does:
- Its own headline: "A 3D game running on a CPU you can zoom into, down to every single NAND gate" (README, first line).
- The computer has 2,603 NAND gates and 127 flip-flops, with a critical path of 67 gates (README, Numbers). It is an 8-bit machine with 16-bit addresses and its own instruction set of 256 opcodes, none illegal (ISA.md section 1).
- The game is a first-person maze, 4.8 KiB, written in the project's own C-like language and compiled by its own compiler (README; LANGUAGE.md).
- Continuous zoom: "blocks open as you approach and close as you leave, with no level switches and no popping" (README). How far a block is open depends on its size on screen (decision record 0014).
- Two engines. A fast arithmetic model runs about 300 million cycles per second. The gate engine runs about 205,000 and counts every change of every wire (README, Numbers). When gates come into view the page hands the CPU over to the gate engine in the middle of an instruction. The two are tested against each other cycle by cycle (README; ARCHITECTURE.md).
- Speed of play: 45 frames per second on the fast engine, 2 to 3 on the gates (README, Numbers).
- From far away, 256 cycles of every frame are computed on the gates so that the lights are real, and the page says it is a sample (PROGRESS.md).
- "Explain" pauses the machine and shows, for each clock cycle, the instruction, the microcode step, the memory action, the blocks at work and every control signal. The step is played back in the order the logic settles (README).
- Any gate can be stuck at 0 or 1. "One stuck NAND in the ALU's adder is enough to wreck the maze." (README)
- The CPU is made of gates; the 64 KiB memory and the devices are arrays. A small memory of 8 x 4 bits is built from gates as an exhibit (decision record 0002).
- Rules it sets itself: "Nothing on screen is an animation of the computer" (README).

What I did not find in it: transistors, a physical chip layout, the program source on the page, the screen or the program inside the zoom, a question from a pixel, a trace to a key press, or an automatic re-run without a claimed cause. The word "source" does not occur in web/index.html, nor in main.ts, programs.ts, explain.ts and lessons.ts; a search of web/src for provenance, listing and textarea found only one unrelated line.

Mine: the closest item among those that this search found. Corrected in review: From Gate to Game and Nothing but NAND are closer. Silicon proves that the zoom, the handover between engines and the honest labelling work in a browser. It goes from the CPU down to gates. We go further at both ends: up to source, machine code and pixels, and down to transistors in a layout. The "why" question is the clearest difference in kind.

## 2. PC

Reference: Asliddin Abdivasiyev (abdivasiyev), 2026, "PC". https://github.com/abdivasiyev/pc . 38 commits, all dated 2026-12-14. I saw no licence file and no hosted page.

Read: README, js/view/panel/alu-view.js, tour.js, layers.js, display-view.js, most of cpu-view.js, js/sim/switch/switch.js, js/sim/gates/adder.js, js/sw/calc.s in part, test/zoom.test.js. I served my copy locally and ran it.

It does:
- "A computer simulated in the browser, from the power supply to the pixels. Press the power button, type 3+5= into the calculator, and follow the key press through every layer." (README)
- The hardware is modelled in JavaScript: RV32IM processor with paging, caches, memory timing, SSD, USB keyboard, interrupts, graphics scan-out. The software is RISC-V assembly: firmware, boot loader, kernel, calculator, clock. It is assembled in the browser at every load (README).
- "Follow last key" builds a tour from the event log: key switch, USB packet, interrupt, kernel, addition, memory, SSD, display (tour.js). In my run the tour had 10 steps, paused the machine, and showed "3+5=8" on the simulated monitor.
- The last addition of the calculator is replayed through a 32-bit adder of 288 NAND gates, then one full adder, then one NAND gate as 4 transistors, then its voltages over time (alu-view.js, tour.js). The page compares the gate result with the processor's result and prints whether they agree (alu-view.js). You click to go from level to level.
- The display view follows one pixel from its memory address through the video signal to the sub-pixels. The program picks the pixel, not the user (display-view.js, function pickPixel).
- "Only the adder is modelled at gate level. The views say which numbers come from which model." (README)

A fault I met: in both of my runs the addition view stayed empty and asked me to type 3+5=, although the calculator had just printed 8. The source keeps only the last 32 arithmetic results of user programs (cpu.js, noteAlu). My guess is that later ones had pushed it out. So I saw the gate and transistor levels in the source code only.

Mine: the closest match for the idea of telling the story of one key press through all layers, and it is also RISC-V. The direction is the opposite of ours. It goes forward from the key along a list of layers fixed in advance, and it does not work out which instruction or gate caused a given pixel. The fault is a useful warning: a short history loses exactly the event the user wants to ask about.

## 3. smolcpu simulator

Reference: Nikhil Raghavendra (starhopp3r), 2026, "smolcpu simulator". Code https://github.com/starhopp3r/smolcpusim , page https://nikhilr.io/smolcpusim/ . Its own commits are dated 2026-12-09 and 2026-12-10, on top of the history of Tiny Tapeout Explorer.

Read: README and NOTICE in full, web/main.js, the preset programs, parts of qspi_ui.js, the README of the processor itself (https://github.com/starhopp3r/smolcpu). Page opened and run.

It does:
- "Extracts and simulates the full 13,086-transistor tt_um_starhopp3r_smolcpu GF180 OASIS netlist directly in the browser via WebAssembly." (README)
- The processor is the author's own 8-bit design, laid out as one Tiny Tapeout tile. The layout extractor, renderer and switch-level engine come from Tiny Tapeout Explorer under the Apache 2.0 licence (README, Credits).
- The page has an assembly editor, an assembler, a listing with address, hex and assembly where the active row is highlighted, and models of the flash and memory chips with a log of bus traffic (README; seen live).
- Six example programs: a counter, Fibonacci, two memory tests, a switch echo, a board counter (source). No game and no screen, only 8 output bits.
- Measured here at the highest speed: about 3,900 to 5,950 clocks per second, and about 40 clocks to fetch one instruction word from flash.

Mine: the closest match for our lower half. Own processor, own assembler, transistors extracted from the layout, all live on one page. Missing are a high-level language, a screen, a game, the gate level, one shared zoom and any cause tracing. Its speed is a realistic guide for our transistor engine.

## 4. Tiny Tapeout Explorer

Reference: Alexander Mordvintsev, 2026, "Tiny Tapeout Explorer". Page https://znah.net/tiny_explorer/ , code https://github.com/znah/tiny_explorer . Commits from 2026-01-25 to 2026-09-16. An earlier version, "TinyTapeout VGA Circuits Simulator", is at https://znah.net/tt09/ .

Read: README, src/fetsim.h, vga.h, extractor.h and main.cpp in full, most of web/app.js, part of web/gds_worker.js. Page opened and run on one chip.

It does:
- "C++ Manhattan-optimized layout parser and circuit extractor running natively in the browser." "Switch-Level Simulation: Interactive logic simulation with native VGA output and real-time signal monitoring." (README)
- It loads any Tiny Tapeout layout or a local file and draws the layers in 3D with the wires lit by their computed level. A slider mixes layer colour with state colour. Another pulls the layers apart (seen live).
- Input pins can be clicked. Speed goes from 1 to 10,000 waves per second, or maximum. One key steps a single wave (web/app.js).
- Method: start from a changed net, walk all conducting transistors, and set the group to 1 only if it is driven by the supply alone. A short counts as 0. A net that nothing drives keeps its old value (src/fetsim.h).
- Measured here on a 2048 game chip (tt_um_2048_vga_game): 56,964 transistors, 38,414 wires and 476,149 rectangles, extracted and ready in 1.6 s.

Mine: this shows that extraction in the browser at load time is practical, even for a chip larger than ours is likely to be. That makes a strong demonstration of honesty: the netlist on the page can come from the picture itself. It has no notion of a program, a gate or a cause.

## 5. FetLoom

Reference: reki2000, 2026, "FetLoom". Code https://github.com/reki2000/fetloom , page https://reki2000.github.io/fetloom/ . 4 commits, 2026-09-26 to 2026-10-12.

Read: README in full; documentation/SPEC.md in part (the start, and from the clock element in section 5 to the end); documentation/REFERENCES.md. Page opened, and the Intel 4004 example run in the die layout view.

It does:
- A small language for circuits made of MOS transistors, compiled in the page and simulated at switch level in WebAssembly. Values are 0, 1, floating or conflict (SPEC.md section 6).
- Its own automatic chip layout: placement by repeated min-cut splitting, routing on two metal layers with an A* search that negotiates congestion, and rectangles on 12 mask layers (SPEC.md section 9).
- The die view colours the wires by their live level. Wheel to zoom, double-click to zoom into a block (README; seen live).
- Examples go from an inverter to two small processors, a 4-bit TD4 and an Intel 4004 look-alike with 24,052 transistors, each running a demo program from a ROM file (README; seen live).
- The simulator works on the circuit from the source text: "the simulator recursively expands them to a flat MOS/net graph" (SPEC.md section 7). I found no extraction back from the layout and no comparison of layout and circuit. A search of src and tests for extract, LVS and DRC found nothing. The page itself reports "649 congested cells" for the 4004 layout.

Mine: the closest match for our own layout tool chain inside a browser page. The difference that matters is that its layout is a picture made from the netlist, while ours is supposed to be the source of the simulated transistors. Extraction and a layout check are what let us claim that. The ROM program, source and machine code have no view of their own here.

## 6. SwitchLab

Reference: Andrew Shevchuk (ashevchuk), 2026, "SwitchLab". Code https://github.com/ashevchuk/simcpu , page https://ashevchuk.github.io/switchlab/ . Latest commit seen 2026-12-19; start date not checked.

Read: README in full; ARCHITECTURE.md on the solver, hierarchy, Soft Lab, small CPU, Z80, machines, rendering, rules and limits; USER.md. The ZX Spectrum demo opened and seen running on the fast interpreter.

It does:
- A transistor-level schematic editor with a live switch-level solver. Circuits fold into chips. A double-click goes inside a chip with live levels at any depth, and a breadcrumb trail leads back out (README; USER.md).
- A Z80 of about 5,100 gate chips, built on transistor-level cells, executes real programs at "about 7 instructions per second" (ARCHITECTURE.md).
- A ZX Spectrum with games runs on an ordinary interpreter at 8,000 instructions per frame. At gate speeds the real circuit is clocked instead and writes its display memory back, so the same screen goes on drawing (ARCHITECTURE.md, Behavioral machines).
- A checking mode "runs ordered and jacobi side by side and throws on a difference no floating node explains" (ARCHITECTURE.md, solver table).

Mine: it covers machine code down to transistors in one place, with games nearby. The way down is one step per double-click, on schematics. The two-solver check is worth copying.

## 7. visual-cpu

Reference: beejmaxx (commit author Bijan), 2026, "visual-cpu". https://github.com/beejmaxx/visual-cpu . 2 commits, both 2026-09-27.

Read: README and src/provenance.rs in full, web/experience.js mostly. Not run, since it needs a local build.

It does:
- An RV32IM computer in Rust and WebAssembly that runs compiled C and assembly. Core, caches, memory and serial port sit on one canvas with pan and zoom. Bundled examples have a source tab (README).
- The ALU is 32 full-adder slices whose computed outputs drive execution. The gates can be inspected bit by bit (README).
- "Click a register, RAM/cache byte, or terminal output byte to inspect its producer and consumers. Click a graph node to return to its cycle." (README)
- "It does not infer origins from equal numbers or track control dependencies." (README)
- Limits are stated: 128 instruction checkpoints, 4,096 clock samples, 8,192 producer nodes, 16,384 tracked bytes, at most 24 nodes drawn. Missing sources are labelled (README).
- Recorded input is replayed. New input typed at an old cycle starts a new branch (README).

Mine: the closest match for the tracing half of our "why" question: from an output byte back through the writes that made it. It stops at data flow. For a game that is not enough, because a pixel is often lit due to a branch that depended on a key, which is a control dependency. Our re-run without the claimed cause covers that case, and I did not find it here.

## 8. Khanin's build kits: "Your Own CPU for a Pocket Game"

Reference: Daniil Khanin, 2026. Kits https://ch.khanin.info/en/ , simulator https://cs.khanin.info . Shown on Hacker News on 20 October 2026 (item 50166302).

Read: the kit index, the overview and introduction of the processor kit, the overview, introduction, lessons 4 and 5 (most) and summary of the memory kit. Paid lessons not read. The simulator page gave me no text, so I have not seen it working.

It does:
- The learner builds devices from transistors and gates in a browser simulator. The processor kit is a 4-bit processor of 6,098 transistors with 512 instructions of program memory. The game "Star Harvest" runs on it as a program. It costs 39 euros and requires another kit of 9,490 transistors (kit index).
- A free kit of 41,840 transistors replaces the ready-made memory (kit index).
- Two engines: "Real computes every transistor, exact but slow; Fast works by gates, much quicker" (kit text).
- The game runs on the self-built memory "in Fast and in REAL", but "it's more comfortable to play in Fast" (memory kit, lesson 5).
- After that kit "the processor has one memory primitive left", the ROM that holds the program (memory kit, summary).

Mine: a game on a home-made processor, computed transistor by transistor apart from the program memory, already exists as a course. It is a schematic to build, without a layout, a continuous zoom or a cause trace.

## 9. Silicon to Screen

Reference: TerrenceStar001, 2026, "Silicon to Screen". Code https://github.com/TerrenceStar001/silicon-to-screen , page https://terrencestar001.github.io/silicon-to-screen/ . Commits 2026-11-01 to 2026-11-03.

Read: README and PRODUCT.md in full, DESIGN.md in part, index.html lines 95 to 260 and 591 to 800. Page opened.

It does:
- A continuous zoom through the stages Input, Software, Board, Memory, CPU and Transistor and back to the display, as a tour of 1 minute 32 seconds with a slider and a small depth map (index.html; seen live).
- The scene is a "pure function of tourTime" (index.html line 135). The transistors blink by the clock of the animation.

Mine: the picture we want, without the machine behind it. It is good evidence that people want this zoom. The page itself is why ours must be able to prove that it is live.

---

# Part 2. Games on transistor-level simulations

## 10. MetalNES

Reference: Icer Addis (iaddis), 2022, "MetalNES". https://github.com/iaddis/metalnes

Read: README in full, source in part. Not run, since it builds on macOS only.

It does:
- "Transistor level NES-001 simulation. Builds on OSX only for now. No MMU support." It builds on the Visual 2C02 and Visual 2A03 netlists and "needs lots of optimization" (README).
- It runs NES program files. Separate windows show the live layout (metal, diffusion, polysilicon, transistors, active nodes; a click selects a shape), the TV picture and a disassembly (README screenshots, source).
- Speed is second-hand: "minutes per frame" in press reports of 2022 and about 2 frames in 3 minutes from one user, both as collected on https://erspicu.github.io/AprVisual/ (comparison page).

Mine: the best existing answer to "a commercial game on extracted transistors with the layout in view". It is a desktop program, the views are not joined by a zoom, and nothing explains a pixel.

## 11. AprVisual

Reference: erspicu, 2026, "AprVisual". Code https://github.com/erspicu/AprVisual , pages https://erspicu.github.io/AprVisual/

Read: README and the pages comparison.html and metalnes.html in full.

It does:
- A switch-level NES engine without a picture: about 142,400 half-cycles per second, about 5.0 s per frame, about 302 times too slow. It passes 146 of 147 test programs (README).
- It tried to compile the chip to logic and to use a graphics card. About 98.9% of the chip's activity could be reduced to logic and registers, yet the direct interpreter stayed fastest (README; study page).
- What helped: groups of only two nodes are the common case and get a short path, and re-evaluations that cannot change anything are removed at the source. Results are compared bit for bit by checksum (README; metalnes.html).

Mine: the best guide to making a switch-level engine fast and to proving that a speed-up changed nothing.

## 12. Other NES and Atari work

VisualNES, SourMesen, https://github.com/SourMesen/VisualNes . Read: README in full. It does: runs NES programs on the 2C02 and 2A03 netlists at about 1/1000 of real speed.

Visual 2C02 and Visual 2A03, Quietust, http://www.qmtpro.com/~nes/chipimages/visual2c02/ and http://www.qmtpro.com/~nes/chipimages/visual2a03/ . Read: page text. It does: browser versions of the Visual6502 simulator for the NES graphics and processor chips, with chip view, probes, palette and sprite memory.

FlawlessChips, Tim Jones, https://github.com/tgjones/FlawlessChips . Read: README. It does: a C# library of transistor-level chips, without a picture.

Breaking NES, emu-russia, https://github.com/emu-russia/breaks . Read: README in full. It does: documents the NES chips as transistor circuits, schematics and hardware description code, with three books in PDF. Its emulator, breaknes, was not read.

Sim2600, Greg James, 2014, in https://github.com/ericmjonas/Sim2600 . Read: README.txt. It does: 6502 plus Atari TIA from the netlists, "It's not an emulator. It's a transistor-level simulation". It needs about 40,000 TIA half-clocks to the first visible pixels.

## 13. Cole Johnson's game chip simulators

Reference: Cole Johnson, 2018 to 2019, blog https://nerdstuffbycole.blogspot.com/

Read: posts of 25 October 2018 and 2 October 2019 in full, 30 September 2018 in part. The simulator pages at nerdydelights.droppages.com answered 403 and were not read.

It does:
- He traced dedicated video game chips (AY-3-8500 Pong and relatives, AY-3-8605 and AY-3-8606) from die photographs by Sean Riddle and ran them in a browser on a simulator like Visual6502's.
- The page shows "The control panel (top), virtual chip (left), and video output (right)" (2019 post).
- "it runs at less than 1% of the actual hardware's speed" (2018 post). "Transistor level simulation unfortunately, is way too slow to be playable." (2018 post)

Mine: the earliest page I found with a playable game design, live transistors from a layout and the video output side by side. These chips have no processor and no program, so there is no source or machine code to show.

## 14. Jonas and Kording: lesions on the simulated 6502

Reference: Eric Jonas and Konrad Paul Kording, 2017, "Could a Neuroscientist Understand a Microprocessor?", PLoS Computational Biology 13(1): e1005268, doi:10.1371/journal.pcbi.1005268 . Code https://github.com/ericmjonas/Sim2600

Read: full text, 24 pages.

It does:
- Uses the Visual6502 netlist (3510 transistors, plus 1018 inferred ones, page 18) with Donkey Kong, Space Invaders and Pitfall.
- Damages each transistor in turn and checks whether the game still boots. 1565 make no difference and 1560 stop every game (page 7). 200 stop two games and 186 stop one (page 18).
- It warns that calling a transistor a "Donkey Kong transistor" on this basis is "grossly misleading" (page 8).
- Speed 1000 clocks per second (page 18). "Too slow to play the game for any reasonable duration" (page 16).

Mine: the most important warning for our "check by removal". Nearly half of the transistors stop everything when removed, so "without it the pixel is not lit" is true for a very large number of parts and explains little by itself. The question must be narrow: this pixel, at this moment, with a short intervention. The answer should also say how many other parts would pass the same test.

---

# Part 3. The Visual6502 family and related chip simulators

## 15. Visual6502

Reference: Greg James, Barry Silverman, Brian Silverman, 2010, "Visualizing a Classic CPU in Action: The 6502", SIGGRAPH 2010 talk (doi 10.1145/1837026.1837061, taken from the reference list of item 14). Site http://visual6502.org/

Read: one-page abstract and slide text, home page, FAQ, JSSim pages, chipsim.js in full, a recovered copy of the wiki at https://gmofishsauce.github.io/v6502demo/wiki/ . Expert page opened.

It does:
- The chip was photographed, about 20,000 shapes were drawn by hand, and the netlist of 3510 transistors was found by intersecting the shapes (abstract, slides). Only 8 errors were found in it (abstract).
- Simulator method (chipsim.js): when a node changes, collect the group of nodes joined through conducting transistors. The group is low if it touches ground, else high if it touches power, else it follows the first pull-up, pull-down or remembered high level. Then repeat for every transistor whose gate changed, at most 100 rounds.
- The circuit is treated as purely digital: no resistance, capacitance or leakage, and no delays (FAQ).
- The expert page has the live chip on the left, memory in hex, a trace table and opcode names. A click lights a whole node. Settings and program can be put in the page address.
- With an Atari TIA added, it produced frames of Space Invaders and Pitfall, not in real time (site, slides).

Mine: the origin of most of this field. Our transistor engine will be this algorithm with CMOS rules. It should be cited together with Bryant's switch-level work, which AprVisual's README names as the root.

## 16. perfect6502

Reference: Michael Steil, https://github.com/mist64/perfect6502 . Read: README in full. It does: a C version of the Visual6502 netlist, at 1/30 of a 1 MHz 6502 on a fast processor of 2025. It runs Commodore BASIC. No picture.

## 17. Visual 6502, Z80 and 2A03 Remix

Reference: Andre Weissflog (floooh), https://github.com/floooh/v6502r , pages https://floooh.github.io/visual6502remix/ and https://floooh.github.io/visualz80remix/ . Read: README in full; 6502 page opened.

It does: runs the perfect6502 engine in WebAssembly with an assembler, a layered chip picture, a trace log that can go back to an earlier cycle, a timing diagram, a view of the differences between two cycles, and a node explorer. All in separate windows, without a game.

Mine: the view of differences between two cycles is a good fit for showing the result of a removal test.

## 18. go6sim

Reference: Carl Edwards, https://github.com/carledwards/go6sim (year not checked). Read: README in full.

It does: a 6502 computer with windows for processor, memory with disassembly, video, logic analyser and a live die. The processor can be switched between an interpreter and a transistor-level engine (about 26 kHz as a native program, slow in the browser). Demos, no playable game.

## 19. Z80 Explorer

Reference: Goran Devic, https://github.com/gdevic/Z80Explorer . Read: README in full. It does: a desktop program with 8,881 transistors and 3,597 nets, layered die, waveforms and scripting. It loads ZX Spectrum snapshots and passes the zexall test.

## 20. Visual ARM1

Reference: Visual6502 team, 2015, http://visual6502.org/sim/varm/armgl.html , titled "ARM1 Gate-level Simulation". Also Ken Shirriff, 2015, "Reverse engineering the ARM1, ancestor of the iPhone's processor", https://www.righto.com/2015/12/reverse-engineering-arm1-ancestor-of.html .

Read: page text and selected passages of the article. The simulator did not start in my browser, because two script files arrive with the wrong file type.

It does: about 25,000 transistors, runs a short built-in program at a couple of cycles per second, shows address and data in hex, and shows layers and live state when you zoom (Shirriff).

## 21. Intel MCS-4 analyzer and simulator

Reference: Lajos Kintli with Tim McNerney, 2008 to 2009. Copy of the page https://supersodasea.github.io/4004.com/mcs4-masks-schematics-sim.html , readme http://alumni.media.mit.edu/~mcnerney/2009-4004/readme.txt .

Read: page and readme in full. The Windows program was not run.

It does:
- Builds one netlist from the chip masks and another from the drawn schematic, matches them, and prints the differences: 1807 against 1741 transistors, 427 against 427 resistors, 2308 against 2176 parts in total, with each difference explained (page).
- Four linked windows show schematic, layout, waveforms and disassembly. A click on a signal finds it in the others. A click on an earlier moment in the waveform shows that instruction and colours the schematic for that moment (readme).
- The program can be written into the metal mask of the ROM chip and read back out of its transistors (readme).

Mine: the most complete linking of instruction, waveform, schematic and layout that I found, from 2009. Two things to borrow: publish the comparison of layout and circuit as a table, and let a click on a past moment recolour every view.

## 22. MOnSter 6502

Reference: Eric Schlaepfer with Evil Mad Scientist Laboratories, first shown 2016, https://monster6502.com/ . Read: page in full.

It does: a working 6502 of single transistors on a board of 12 x 15 inches. 4769 parts in total, 3218 transistors and 1019 resistors for the 6502 itself, 313 LEDs. It runs at about 1/20 of the original speed. A physical object, not a page.

---

# Part 4. Layout viewers and single-device tools

## 23. SiliWiz

Reference: Tiny Tapeout, https://tinytapeout.com/siliwiz/ , code https://github.com/TinyTapeout/siliwiz . Read: README in full, lesson list. App not opened.

It does: the user draws the layout of one device; the page extracts it with Magic and simulates it with a reduced ngspice. Lessons cover resistor, capacitor, transistors and inverters.

Mine: covers the last step below ours, from layout shapes to currents, for a single device.

## 24. Tiny Tapeout layout viewers

2D chip viewer: Tiny Tapeout news of 28 June 2025, "Chip viewer gets major upgrade", viewer https://tinytapeout.github.io/tt07-chip-imaging/#url=data/tt07.json . Read: the news text and an article by Gareth Halfacree on Hackster; viewer not opened. It does: die photo, layout layers and a map of the shared chip, with links from each tile to its project and source repository. The texts mention no simulation.

3D viewer: https://gds-viewer.tinytapeout.com . Read: page text and README of the repository. It does: draws layers in 3D, hides fill cells, isolates and zooms to a selected cell, accepts a dropped file. No simulation mentioned.

## 25. Other viewers

EPFL ChipExplorer3D, https://www.epfl.ch/labs/esl/chipexplorer3d/ . Read: page. It does: 3D layout for children; layers build up one by one, with a hair and a blood cell for scale.

Reticle, Josef Long (AlpharomeroJL), 2026, https://github.com/AlpharomeroJL/reticle . Read: first 60 lines of the README. It does: a layout editor in the browser with live design rule checks. It streams a 3.01 GiB layout by fetching 188 KiB for the first view, and links reproduce an exact view. The part I read mentions no circuit simulation.

---

# Part 5. Other relatives

## 26. c64-hw-simulator

Reference: antirez, 2026, https://github.com/antirez/c64-hw-simulator . Read: README in full; Hacker News discussion 50100366.

It does: simulates the boards of a Commodore 64 and a ZX Spectrum at the level of chip pins. You lift, short or remove a pin or chip and watch the picture change. "that garbage was computed from the circuit, not chosen by someone who knew what to expect" and "A matching symptom is a clue, not a proof" (README). It runs at 31% to 48% of the speed of a real C64 on three fast computers (README).

Mine: the nearest in spirit to a removal test on a picture. The user chooses the fault. A reader on Hacker News wished for the reverse, from a symptom back to the fault, which is close to our question.

## 27. Quest for Tetris

Reference: PhiNotPi, El'endia Starman, K Zhang, Muddyfish, Kritixi Lithos, Mego, Quartata, 2017, answer to "Build a working game of Tetris in Conway's Game of Life", https://codegolf.stackexchange.com/questions/11880 . Read: a cached copy, part 1 in full, selected lines of parts 2 to 6.

It does: Tetris in a language of their own, compiled for a processor of their own, built from gates made in the Game of Life. The pattern is 2,940,928 x 10,295,296 cells. For playing they point to an interpreter.

Mine: the best-known example of building every level on the one below for this very game. It cannot be played in its full form.

## 28. Short entries

- NAND, Arhan Chaudhary, https://nand.arhan.sh/ , code https://github.com/ArhanChaudhary/NAND . Read: README sections on examples, hardware, how it works and FAQ; opened. A 16-bit nand2tetris computer in the browser with its own compiler and editor; Pong and 2048 are playable. No picture of the gates.
- nand, Matthew Kuss, https://matthewjkuss.github.io/nand/ . Read: README; opened. States the goal of simulating the nand2tetris machine "with a Google Maps style interface". Today it shows one multiplexer as nested boxes.
- From Switch to CPU, https://switchtocpu.com/ (author and year not checked). Read: home page text only. A course from the MOSFET to a RISC-V processor and beyond: "Every box on screen is transparent: open it and keep going down until you reach silicon."
- Inside a 3nm CPU, Mohammad Navidi, 2026, https://github.com/NavidixStudio/inside-a-3nm-cpu . Read: README. Five scenes from chip package to one transistor, with a working 4-bit adder. Separate small models, no running game.
- Siliconia, Imshad18, 2026, https://github.com/Imshad18/Siliconia . Read: README; the hosted page gave 404. A 3D sandbox of known chips with simplified models and a virtual computer with snake.
- Inside the Machine, p3xz, 2026, https://github.com/p3xz/testic1 . Read: first 80 lines of the README. A scroll-driven 3D trip from computer to MOSFET, as illustration.
- Device Anatomy, Shaikhah Alkhadhr, Kuwait University, https://shaikhathegreen.github.io/Device-Anatomy/ . Read: page text; start screen opened. Zoom levels laptop, board, chip, pipeline, cell, matched to the layers in Tanenbaum's textbook.
- microCeption, jsgonsette, https://jsgonsette.github.io/microception/v0.4/ . Read: landing page and welcome screen only. A very simple processor simulator.
- Pixel art 4004, onilink_, 2019, https://pixeljoint.com/pixelart/130104.htm . Read: page. A transistor simulator that works directly on a drawn bitmap.

---

# Ideas worth borrowing

- Hand over between a fast engine and the true engine at a cycle boundary, test them in lockstep, and test that every flip-flop is part of the processor state that is handed over (Silicon).
- When the view is far away, compute a small number of cycles per frame on the true engine and label it a sample (Silicon).
- Open blocks by their size on screen, and test that nothing pops (Silicon).
- Break a gate by rewiring it to a constant, so the inner loop does not pay for it (Silicon).
- Extract the netlist from the layout in the browser while loading, and show the counts (Tiny Tapeout Explorer).
- Run two solvers side by side in a test and stop at the first difference (SwitchLab).
- Link values by recorded writes, never because two numbers are equal. Label sources that fell out of the history (visual-cpu).
- Keep the event the user will ask about. A fixed short list loses it (seen in PC).
- Print the gate result beside the processor result and say whether they agree (PC).
- Publish the comparison between layout and circuit as a table (Kintli and McNerney).
- Ask removal questions narrowly, and report how many other parts are also necessary (from Jonas and Kording).
- Write down the expected symptom before running a fault test (c64-hw-simulator did this for 31 faults).
- Put place, program and engine into the page address (Silicon, Visual6502).

# Not covered

- Seen in search results only and not read: CoreTrace (Hacker News 49281755), GateBoy, Nicholas Carlini's 4004 entry for the IOCCC, GDS2WebGL, GDS3D, kwasm, GDSJam, ChipAnnotationViewer (404), the OpenROAD web viewer (404), zxplay/vz80r, Silicon-Roots, siliconpr0n chip maps, Akita and Daisen, a 3D chip explorer at ecrionix.org, an 8-bit CPU simulator by devmuaz, graphics debuggers with a pixel history (Microsoft PIX, NVIDIA Nsight).
- Refused or blocked, not bypassed: Cole Johnson's simulator pages (403), a Future of Coding thread that proposes a zoomable map from "a game running" down to registers and caches (429, bot check), the nesdev wiki (403, a recovered copy of the visual6502 wiki was used), an AtariAge thread (403), bit-logic.itch.io/baremetal (403), two papers on 6502 simulation at ejournals.eu (certificate check failed).
- Downloaded but not read: the Megaprocessor home page, The Register's article on the ARM1 simulator.
- Not run: MetalNES, Z80 Explorer, Kintli's program, visual-cpu. Visual ARM1 did not start. Khanin's simulator was not seen working.
- Silicon's source code was searched for words but not read.
- Searches were in English only. No patents and no academic databases were searched.

# Search log

All queries as typed, in order. Queries 1 to 17, 19, 20, 22 and 23 used the standard mode of the WebSearch tool. Queries 18, 21 and 24 to 30 used the extended mode. "Whole project" marks the queries aimed at finding something that already does all of it.

1. `Visual6502 transistor-level simulator 6502 how it works switch-level simulation from extracted layout die photographs`
2. `interactive web page zoom from game screen to source code to machine code to processor to logic gates to transistors live simulation` (whole project; found nothing that does it)
3. `transistor-level NES simulator plays game MetalNES visual die layout`
4. `perfect6502 netlist simulator C transistor switch level speed Michael Steil` (led to AprVisual and FlawlessChips)
5. `Intel 4004 transistor level simulator Busicom calculator Lajos Kintli mask layout live simulation program listing`
6. `Tiny Tapeout GDS viewer 3D layout simulate signals live design in browser VGA game transistor` (led to Tiny Tapeout Explorer and ChipExplorer3D)
7. `play Tetris on transistor-level simulated CPU in browser with chip layout lighting up` (no such page; led to go6sim and Visual ARM1)
8. `explorable explanation whole computer continuous zoom from running video game down to individual transistors all simulated live` (whole project; nothing relevant; led to the Future of Coding thread and microCeption)
9. `visual RISC-V CPU transistor-level simulation in browser chip layout GDS runs program show machine code` (nothing relevant)
10. `SiliWiz semiconductor layout simulator browser Tiny Tapeout draw MOSFET cross section SPICE`
11. `Future of Coding thread zoomable map "game running" zoom down to registers caches each layer explained visually visualizing understanding assembly` (nothing relevant)
12. `reverse engineered Pong chip AY-3-8500 transistor level simulation play in browser die` (led to Cole Johnson)
13. `Tetris computer in Conway's Game of Life QFTASM Cogol compiler RISC processor zoom metapixel working game`
14. `"switch-level" OR "transistor-level" simulation web page "source code" assembler integrated live die view 6502 remix machine code editor` (nothing new)
15. `semantic zoom computer abstraction layers visualization software to silicon "zoom" web app CPU gates transistors running program educational` (whole project; led to Device Anatomy)
16. `zoomable chip map web viewer annotated die shot tiles like Google Maps siliconpr0n map interactive floorplan CPU die` (viewers only)
17. `Visual ARM1 simulator browser Dave Mugridge visual6502 transistor simulation runs code WebGL how it works`
18. `"Powers of Ten" style zoom into a running computer: screen, code, CPU, adder, NAND gate, transistor, interactive website simulated from scratch` (whole project; nothing relevant)
19. `nand to tetris simulation showing every gate live on one zoomable canvas while Tetris runs on the CPU, NAND gate level computer visualizer` (led to nand by Kuss and NAND by Chaudhary)
20. `click a pixel and trace why it is lit back through instruction, gates and transistors to key press, hardware simulation causal trace visualization` (nothing relevant)
21. `website that lets you zoom infinitely into a working computer simulation, from display down to transistors, live CPU, "zoom in" on logic gates while program runs, Show HN` (whole project; led to Silicon to Screen, visual-cpu, Siliconia, SwitchLab)
22. `RISC-V Tiny Tapeout chip gate-level netlist simulation browser runs Tetris or game from flash, GDS viewer showing live signals WebAssembly CXXRTL Verilator` (nothing new)
23. `visual Z80 simulator visual6502 team "visual Z80" transistor netlist browser z80 die live simulation ZX Spectrum game transistor level` (led to Z80 Explorer)
24. `github single page web app zoom from game pixels to transistors simulated computer "gate-level" RISC-V "zoom" layout compiler own language Tetris explorable 2026` (whole project; nothing relevant)
25. `"transistor-level" OR "switch-level" CPU simulator browser 2026 Show HN zoom into chip instruction register gate transistor hierarchy drill down program counter highlighted source` (led to the smolcpu simulator and Khanin's kits)
   Then four queries to the Hacker News search API, limited to Show HN posts: `transistor zoom cpu simulator` (0 hits), `computer transistors zoom` (0 hits), `nand gates tetris browser` (4 hits, none relevant), `visualize cpu gates` (1 hit, not relevant)
26. `one web page whole computer from source code to silicon: compiler, machine code, CPU, standard cells, layout, transistors all live and zoomable, play a game on it` (whole project; found Silicon by PauLopNun, the closest item, and Inside the Machine)
27. `simulate RISC-V core from GDS layout switch-level in browser WebAssembly extracted transistors runs firmware live die view tiny_explorer fork` (nothing relevant)
28. `github "zoom" CPU "down to" transistors game running in browser simulated transistor by transistor "from scratch" compiler layout 2026` (whole project; found PC, FetLoom and Inside a 3nm CPU)
29. `"every transistor" simulated CPU in browser plays Tetris OR Snake OR Pong, zoom from screen to silicon, own instruction set, live wires glow, demo` (whole project; led to Reticle and From Switch to CPU)
30. `"why is this pixel" OR "why did this pixel" trace causes hardware simulation counterfactual rerun without, explain pixel back to instruction and input, interactive debugger web` (only graphics debuggers with a pixel history; nothing on whole machines)

The last wide queries (21, 25, 26, 28) each found close items that the earlier ones had missed. That suggests there may be more, and that a repeat of the search before publication is worth the time.
