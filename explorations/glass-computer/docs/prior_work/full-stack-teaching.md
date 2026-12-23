# Prior work: teaching a whole computer, from gates to games

Search date: 23 December 2026. One searcher, 42 web queries, about 50 items looked at.

## What this file is for

Our project is a web page that shows one complete simulated computer running a small falling-blocks game. The reader can zoom without a cut from the screen to the program, the machine code, the processor, its adder and registers, the logic gates and single transistors. Everything on view is live. The reader can also click a pixel, ask why it is lit, and get a chain of causes that the page checks by re-running the machine without each cause.

This file asks one question of every earlier work in the cluster "teaching a whole computer": how does it link its levels? Some use separate chapters or separate tools. Some have one live model that you open step by step. Very few have one live model that you can move through continuously.

Each entry has four parts. The first line is the reference. "Read" says exactly what I read. "It does" gives facts with their location. "Mine" is my own inference and is kept apart from the facts.

One limit applies to every entry. I read documents and source code. I did not run any of these programs or operate any of these pages in a browser, so I cannot speak about how they feel, how fast they are on a given machine, or whether a live site matches its source code today.

## Main findings

Nothing I found does the whole of our project. The parts exist, but in different works.

Corrected in review, 23 December 2026: a second search found three works that these 42 queries missed or did not open, and they change the next paragraphs. From Gate to Game (October 2026) zooms without a cut from a pixel of a running game through its source line, machine word, processor and gates to one transistor. Nothing but NAND (December 2026) zooms from a running game into one routed chip, down to one transistor. From Switch to CPU (November 2026) opens blocks as you zoom, down to transistors, and answers "Why?" for any wire. All three are described in `zoom-interfaces.md`, section 4. They are closer to our project than the entries named below, which remain the closest within this file.

The closest on the zoom is an unfinished RISC-V schematic by Brendan Bycroft (entry 2). In its source code, wheel zoom is continuous, and a component's inner circuit appears in place, with live values, once the component is large enough on screen. It stops at logic gates, has no screen or game, and is switched off on the author's public site.

The closest finished and public work is Simten (entry 1). It has a RISC-V computer that runs compiled C, can be opened down to gates, and can be stepped backwards in time. A separate page shows the source code beside the machine instructions and the running pipeline. For basic parts such as the adder, the gates on view are a proven equivalent copy that runs beside the machine, not the part that computes. Its zoom is a sequence of animated openings, not one continuous movement.

The closest on transistors and layout is Tiny Tapeout Explorer (entry 3). It extracts transistors from real chip layout files in the browser, simulates them as switches, and shows the resulting video output. One of its featured chips is a replica of the Atari 2600 game console. It shows nothing above the chip: no program, no source code, no compiler.

The closest on the whole software stack is Nand2Tetris and the works built on it (entries 7 and 8). They go from gates to a language, a compiler and games, but they link the levels through separate tools or do not show the gates while the game runs.

I found no work in this cluster that answers "why is this pixel lit", and none that checks a claimed cause by re-running without it. The nearest relative is Simten's highlight of everything that feeds a clicked node, which follows wires inside one diagram and does not follow time or cross levels.

These are statements about what I found, not proof that nothing else exists. Small personal projects are easy to miss. Entries 4 and 2, both close to our idea of the zoom, turned up only on queries 38 and 41 of 42.

## How each work links its levels

"Gates compute" asks whether the gates (or transistors) that are shown are the ones that produce the result, or only a picture or a side calculation.

| Work | Levels it has | How the levels are linked | Gates compute? | Runs a game? |
|---|---|---|---|---|
| 1. Simten | C, machine code, pipeline, blocks, gates | One live model, opened step by step with an animation; a separate debugger page puts source, instructions and pipeline side by side | Partly | Yes, but the playable ones have no processor, except on a separate NES page |
| 2. Bycroft CPU simulation | Machine code, processor, blocks, gates | One live model, continuous zoom | Partly | No |
| 3. Tiny Tapeout Explorer | Layout, transistors, wires, video output | One live model, continuous zoom over the layout | Yes | Game chips are among its designs; I saw none run |
| 4. Kuss, "Nand" | Multiplexer to NAND | One live model, map-style zoom planned | Yes | No |
| 5. Ember | C, assembly, datapath, bit tables | Panels opened by a click | No | A small Pong runs on the processor; Tetris bypasses it |
| 6. Visual 6502 family | Program listing, functional blocks, transistors | One live chip picture beside tables | Yes | Not in what I read |
| 7. Nand2Tetris | Gates, chips, processor, assembly, virtual machine, language, operating system | Separate tools that pass files | Yes in the hardware simulator, no in the faster emulators | Yes |
| 8. NAND (Chaudhary) | Same as 7 | One web program; I found no view that links the levels | Yes, but not shown | Yes |
| 9. NandGame | Relays, gates, processor, assembly, stack machine, code generation | Separate levels | Not checked | Small puzzles |
| 10. Turing Complete | Gates to processor to assembly | Separate levels, one sandbox | Not checked | Player builds them |
| 11. MHRD | Gates to processor | Separate tasks in a text language | Not checked | No |
| 13. Petzold's site | Gates to processor parts | Separate pages per book chapter | Yes, each page alone | No |
| 14. Digital Logic Sim | Gates to whatever the user builds | Nested chips | Not checked | User-built |
| 15. Quest for Tetris | Life cells, metapixels, gates, processor, assembly, language | One object, everything visible at once, tools beside it | Yes | Yes |
| 16. Computerraria | In-game wiring, processor, Rust | One object, everything visible at once | Yes | Yes, Pong |
| 17. CHUNGUS 2 | In-game circuits, processor, assembly | One object, everything visible at once | Yes | Yes, in sped-up video |
| 18. Megaprocessor | Transistors, gates, processor, program | One physical object, a lamp on every signal | Yes | Yes, Tetris |
| 20. Ripes | C, assembly, machine code, pipeline, cache | One program with several views | No gates in what I read | Not in what I read |
| 21. DLSim 3 | Gates to processor | One diagram, opened by clicking | Depends on the component | No |

## Group A. Live models that go down through levels

### 1. Simten

Reference: simtenHQ, Simten, 2026. https://simten.dev and https://github.com/simtenHQ/simten (commit 5deeb53, 23 December 2026). Announced on Hacker News, item 48460682, June 2026.

Read: the announcement; the repository README; `apps/web/content/docs/how-it-works.mdx`; the example catalogue; `packages/react/src/canvas/` files `trace.tsx`, `drill-down-view.ts`, `drill-target.ts` and the start of `reveal.ts`; `nes/demo/README.md`; the debugger page (`cpu-debugger/CPUDebugger.tsx`, start of `useRV32IDebugger.ts`); the start of the firmware file `snake.c`; the README of the puzzle game; the text of several blog and lesson pages in the repository. Not run.

It does:
- Circuits are written in TypeScript and simulated in the browser (announcement text).
- Double-clicking a part opens its insides. "The inspector keeps zooming as long as there's structure to peel" (`how-it-works.mdx`, section 2, line 60).
- The opening is a short animation. The inside view grows out of the part's box in 320 ms and shrinks back in 260 ms (`reveal.ts`, lines 2, 26, 27).
- A basic part such as `Adder` computes its sum in one step. Opening it shows a gate-level version that was proven equivalent, but "the reference build is never elaborated into the running netlist"; it runs as a second session for display (`drill-target.ts`, lines 7 to 14).
- Clicking a node lights everything that feeds it (`trace.tsx`, lines 2 and 3, function `upstreamCone`, line 49).
- "Every value, every wire, every cycle is recorded", and the user can move backwards in time (`how-it-works.mdx`, section 4, line 103).
- The catalogue has a five-stage RV32I computer "running real C or Rust", checked against the Spike simulator (`catalog.ts`, line 148), and a playable Snake "in pure logic, no CPU" (line 52).
- The catalogue also has the NES console as a circuit that can be opened. Its processor runs a small built-in program that draws the Simten logo. One frame takes about 9 seconds (`catalog.ts`, lines 12 to 23 and 352).
- A debugger page shows a code editor for C, C++, assembly or Rust beside the disassembled program, the five pipeline stages, the registers, and a plain sentence for each instruction. The machine behind it is the simulated circuit (`CPUDebugger.tsx`, lines 464 to 543; `useRV32IDebugger.ts`, line 5). I found no link from a source line to its instructions.
- The only game I found for the RISC-V processor is a Snake in C that plays by itself, takes no key presses and prints text over a serial line. It is meant for a hardware board and marked "untested on FPGA" (`firmware/snake.c`, lines 1 to 10; `hardware/README.md`, demo status table).
- A separate puzzle game, https://play.simten.dev, goes from a NAND gate to a processor. When an answer is wrong it says which output is wrong, not what caused it (`apps/game/src/game/explain.ts`).
- A separate NES page loads real cartridges and runs at about real-time speed. It is compiled to WebAssembly from exported Verilog and is not the diagram you can open (`nes/demo/README.md`, lines 3 to 20).
- A text search of the repository for transistor, nmos, pmos and cmos found only prose and the name "NMOS 6502".

Mine: this is the nearest public competitor. It already covers "RISC-V in the browser, running compiled C, open it down to gates, step back in time", and it shows source next to instructions. What I did not find in it is what we should make sure to deliver: a playable game whose pixels come from the RISC-V machine, one unbroken zoom, a link from each source line to its instructions, transistors and layout, and an answer to "why". It is under active work (the last commit is from today), so the gap may shrink.

### 2. CPU Simulation, in Brendan Bycroft's repository

Reference: Brendan Bycroft, "CPU Simulation" (work in progress), 2023 to 2026. https://github.com/bbycroft/llm-viz, folder `src/cpu` (commit 9da9374, 11 August 2026). The same repository holds his better known LLM Visualization.

Read: the repository README; `src/cpu/README.md`; `SubSchematics.tsx`, `render/CanvasRenderHelpers.tsx`, part of `render/SchematicRender.tsx`, part of `CpuExecution.tsx`, the wheel handling in `CanvasEventHandler.tsx`, the list of schematics and the component types they use, the guide pages, `config/features.ts`. Not run.

It does:
- The README describes "a 2D digital schematic editor with full a execution model, showcasing a simple RISC-V based CPU", and says it is "WIP; not exposed yet!" (wording as in the original).
- The route returns "not found" in production builds (`config/features.ts`). The address https://bbycroft.net/cpu gave me only an empty error shell, and the author's home page lists only the language model project.
- Wheel zoom is continuous and eased, over a scale range from 0.01 to 100000 (`CanvasEventHandler.tsx`, lines 491 to 555).
- A component's inner circuit is drawn in place, inside its own outline, when a grid cell is larger than 15 pixels and the component covers an area larger than 170 by 170 pixels (`CanvasRenderHelpers.tsx`, function `shouldRenderComp`). The drawing function calls itself for each nested level (`SchematicRender.tsx`, comment "nested rendering!!!!").
- Nested circuits are part of the running model and receive the real input values. When a component has both a code version and an inner circuit, the rest of the machine uses the code's output, because "that's faster" (`CpuExecution.tsx`, comment in `populateExecutionModel`).
- The levels go from the processor with registers, ROM, RAM, decoder and LED output (`riscvBasicSchematic.tsx`) to the inside of the arithmetic unit, to a 32-bit ripple adder, to a one-bit adder made of two XOR, two AND and one OR gate (`singleBitAdderSchematic.tsx`).
- I found no inner circuit for the register file, ROM or RAM in the list of 18 schematics, and no mention of transistors in the folder.
- The programs offered are small tests, such as one that blinks the LEDs (`library/CodeSuiteManager.tsx`, lines 24 to 28). Output is a row of LEDs. A 2D display is listed as future work (`src/app/cpu/guide/page.tsx`).

Mine: this is the most important find for any claim about the zoom. Continuous zoom into a live RISC-V processor down to gates has been built before, although it is unfinished and not public. We should cite it and not claim that idea as new. What remains different is the range (screen, source and machine code above; transistors and layout below), a game as the running program, and the "why" question. The rule for when to show the inside, based on size in pixels, is simple and worth copying.

### 3. Tiny Tapeout Explorer, and its predecessor tt09

Reference: Alexander Mordvintsev, Tiny Tapeout Explorer, 2026. https://znah.net/tiny_explorer/ and https://github.com/znah/tiny_explorer (commit ccb2b28, 16 September 2026). Predecessor: "TinyTapeout VGA Circuits Simulator", update of 27 January 2025, https://znah.net/tt09.

Read: the landing page, the README in full, `src/fetsim.h` in full, parts of `web/circuit_viewer.js`; the tt09 page in full; the Tiny Tapeout page for the Atari design. Not run.

It does:
- It reads chip layout files (GDSII and OASIS) and extracts the circuit in the browser, using C++ compiled to WebAssembly (README, line 7).
- Under the heading of switch-level simulation it offers "Interactive logic simulation with native VGA output and real-time signal monitoring" (README, line 9).
- The simulator keeps a queue of wires that may have changed. For each one it finds the group of wires joined through conducting transistors, sets the group from the supply it touches, and leaves an unconnected group at its old value. It counts short circuits (`fetsim.h`, lines 89 to 240).
- Zoom is continuous, held as the logarithm of the scale (`circuit_viewer.js`, lines 313 to 345).
- The landing page features "Tiny Atari 2600". The Tiny Tapeout page for that design (https://tinytapeout.com/chips/tt09/tt_um_rejunity_atari2600/) calls it a replica of the Atari 2600 by Renaldas Zioma, with joystick inputs.
- The tt09 page simulates circuits taken from their layout at gate level and draws gate activity together with the screen. Its list includes a 2048 game and a dinosaur game.

Mine: "the picture on screen comes from transistors found in the layout, live in the browser" already exists here, and with a game console. We cannot claim that part as new. The Atari replica does contain a processor that runs a program, but nothing above the chip is shown. I did not check which game it runs or how fast. Its simulator design is close to what we need, and the topic belongs mainly to the transistor simulator cluster.

### 4. Nand, by Matthew James Kuss

Reference: Matthew James Kuss, "Nand", 2019, README updated 2020. https://github.com/matthewjkuss/nand (commit bc06375).

Read: README, notes, the chip definitions, the zoom component and the main page component, and the screenshot. Not run.

It does:
- The README states the aim: "to simulate the Hack machine from Nand2Tetris with a Google Maps style interface".
- The status line says it can "simulate a multiplexer, and visualise it with basic graphics and navigation capabilities".
- One component has wheel zoom and draws a chip's inner design when the scale reaches 2.0 (`map-display.component.ts`, `chip-display.component.html`). In the last version the main page has this component commented out and shows a fixed nested drawing instead (`app.component.html`).

Mine: this is the earliest clear statement I found of the idea of a map-style zoom through a whole teaching computer. It stopped at one small chip. It is useful as a dated precedent and as a warning about scope.

### 5. Ember

Reference: raya-ac, ember-cpu, April 2026. https://github.com/raya-ac/ember-cpu (commit 9980d0b).

Read: README in full; source files `GateView.tsx`, `CpuDiagram.tsx`, `alu.ts`, `registers.ts`, `cpu.ts`, all of `cpu/gates/`, `App.tsx`, `main.tsx`, parts of `Tetris.tsx`, `DoomReal.tsx` and `programs.ts`. Not run.

It does, according to its README: a 32-bit processor made from scratch with its own instruction set, assembler, C compiler and just-in-time compiler, "with full datapath visualization down to the gate level" (line 3), Doom, and "Tetris on Ember CPU" (line 38).

What the source shows:
- The arithmetic unit uses ordinary JavaScript arithmetic (`alu.ts`, line 23). The gate-level adder is used only by the display panel, which computes the sum again for show (`GateView.tsx`, lines 76 to 79). The panel text says 32 full adders, but the call uses the default width of 16 (`gates/adder.ts`, line 50).
- The flip-flop and multiplexer gate files are not used by any other file.
- Tetris is a separate web component that imports only React and never touches the processor (`Tetris.tsx`, lines 1 to 3).
- A small Pong on an 8 by 8 grid does run on the processor. It is written in Ember assembly and answers the arrow keys (`programs.ts`, from line 412). A version in C is among the compiler's examples (`compiler.ts`, line 91).
- For Doom the README itself explains that the game runs as WebAssembly in a separate frame and that the Ember processor copies the finished pixels to the screen (README, line 9).

Mine: by its description this is almost our feature list, so readers may bring it up. By its code, the gates do not compute, and the large games do not run on the processor, although the small Pong does. It is a clear example of the trap we must avoid. Whatever the page says is live should be live, and where a shortcut is used the page should say so.

### 6. The Visual 6502 family

Reference: Tomasz Wojtowicz, "Visualizing CPU Microarchitecture", Schedae Informaticae, vol. 24 (2015), pp. 197 to 210, doi 10.4467/20838476SI.16.017.4358.

Read: full text of the paper.

It does:
- It builds on the transistor-level Visual 6502 model, moved to Java with OpenGL (section 3).
- It draws named overlays on the chip picture, such as the arithmetic unit and the instruction decoder, and shows bus and register values beside them. A table lists the state at every half cycle next to the disassembled program.
- It highlights the segments that changed in each cycle (section 3.5, figure 5).
- Speeds given in section 3.7: about 25 cycles per second for the first Visual 6502, about 250 later, about 1000 for a C version, and 500 to 700 for the paper's version with the picture on.
- About 10 percent of the 1704 segments change in a cycle, while the simulator evaluates about five times more segments than change. A cycle can need up to 30 rounds to settle (section 3.7).

Mine: the overlays are a bridge between a picture of transistors and the names people use, which our page needs at the same point in the zoom. The 10 percent figure is an argument for event-driven simulation at the transistor level.

Related programs, read less deeply:
- Visual6502 remix, https://github.com/floooh/v6502r (README read in full): 6502, Z80 and 2A03 chips in the browser, with a log that can return to an earlier cycle and a view of the difference between two cycles.
- MetalNES, https://github.com/iaddis/metalnes (README read, five lines): transistor-level simulation of the NES console, macOS only at the time of writing.
- AprVisual, https://erspicu.github.io/AprVisual/ (first part of the page read, the rest by text search): switch-level simulation of the NES processor and picture chip. After simplification it simulates 26,775 transistors. The page reports 5.02 seconds per frame in one test run, and elsewhere a gap of about 393 times to the speed of the real console. The two figures belong to different stages of the work.
- GateBoy by Austin Appleby, https://github.com/aappleby/MetroBoy (README read): gate-level simulation of the Game Boy chip, reverse-engineered from photographs of the die, with 2674 active cells; the processor inside is not taken from the die. It runs at 6 to 8 frames per second as a native program. A rewritten version with identical behaviour, LogicBoy, runs at more than 60. Debug builds add flags to every wire that check that no gate is read before it is updated.

Mine: the AprVisual and GateBoy figures show what "every transistor live" or "every gate live" costs at game speed for machines of that size. Our transistor view will probably have to run a small region, or run slowly, while a faster model drives the game.

## Group B. Courses and games that build a computer from the bottom up

### 7. Nand2Tetris

Reference: Noam Nisan and Shimon Schocken, the Nand to Tetris course and software, https://www.nand2tetris.org/software; browser version at https://github.com/nand2tetris/web-ide. The web version's README names the course book as The Elements of Computing Systems, MIT Press, second edition, 2021. Article on the course: Shimon Schocken, "Nand to Tetris: Building a Modern Computer System from First Principles", Communications of the ACM, vol. 67, no. 5, May 2024, pp. 76 to 85, doi 10.1145/3626513 (record checked at Crossref).

Read: the software page in full, the web version's README in full, and the page of project 9. Not read: the book, and the article (the publisher's site refused automated access).

It does:
- It supplies separate tools: hardware simulator, CPU emulator, virtual machine emulator, assembler and compiler (software page).
- The levels are linked by files. The compiler turns the Jack language into virtual machine code, that becomes assembly, and that becomes binary. The binary "can be executed directly on the Computer chip (in the hardware simulator), or emulated on the supplied CPU Emulator (much faster and more convenient)" (software page, Assembler entry).
- The browser version is one page "with separate sections for Hack Hardware, CPU, and VM emulators", and the emulators share simulator code (web version README, lines 66 to 68).
- Chips are checked with test scripts, output files and comparison files (same README, line 56).
- In project 9 students write a simple game or similar program in Jack. The page suggests Tetris, Snake and Pong, among others (https://www.nand2tetris.org/project09).

Mine: this is the reference point for our idea of a whole computer made from scratch, and most readers will compare us with it. It teaches by building. Our page teaches by looking and asking. It has no transistors, no layout and no view that follows one event down through all levels.

### 8. NAND, by Arhan Chaudhary

Reference: Arhan Chaudhary, NAND, 2024. https://nand.arhan.sh and https://github.com/ArhanChaudhary/NAND. Hacker News item 40159278, April 2024.

Read: the first half of the README, the section "How does NAND work?", the FAQ, and the list of interface components in the source (commit 98b017e, 24 June 2026). Not run.

It does:
- "A Turing equivalent 16-bit computer made entirely from a clock and NAND gates emulated on the web", with its own processor, assembler, virtual machine, compiler and editor, based on the Nand2Tetris platform (README, line 23). Programs include Pong and 2048 (lines 95 to 103).
- The FAQ (around line 1275) says the compiler and translator are in TypeScript, and the gate simulator, written in Rust, "only occupies a small part of the overall codebase" and is "a laughably high-level abstraction".
- The README explains the hardware with still diagrams. The interface has ten components, among them a code editor, a memory view and the computer's screen. None of them is a view of the gates (`src/app/`), and a text search for schematic, zoom, waveform and similar words in the source found nothing.

Mine: games already run in a browser on simulated gates with a home-made language and compiler. The difference is that here you cannot see it happen. The frank FAQ is a good model for our own statement of what is simulated at which level.

### 9. NandGame

Reference: NandGame, https://nandgame.com.

Read: the page and, taken from its script, the titles of 123 level entries and a few of their texts. Levels not played.

It does: the levels start with a NAND gate made of relays and go through adders, latches, registers, arithmetic unit, control unit and computer, then machine code, assembly, keyboard and display, a stack machine, function calls, and a small language with "Tokenize", "Grammar" and "Code generation". A side branch builds NAND from CMOS transistors, and others cover floating-point arithmetic and multitasking. The about text says the game is inspired by Nand2Tetris.

Mine: it has a wide range of levels, linked only by "what you built becomes a part in the next level". The relay as a first switch, before the transistor, is a helpful teaching step.

### 10. Turing Complete

Reference: LevelHead, Turing Complete, early access since 2 October 2021. https://store.steampowered.com/app/1444480/Turing_Complete/

Read: the store page. Not played.

It does: puzzles from NAND gates to arithmetic, memory and "full CPU architectures", then programming in an assembly language that players can design. Players can add screens, sound and keyboard input.

Mine: this is the best known game of this kind. Simten's author names it as an inspiration. It does not explain a machine to a visitor who has not built it.

### 11. MHRD

Reference: Funghisoft, MHRD, 5 January 2017. https://store.steampowered.com/app/576030/MHRD/

Read: the store page. Not played.

It does: more than 20 specifications solved in a text hardware language, ending with a working processor.

Mine: little overlap beyond the subject.

### 12. Newer games on the same theme

Read: store pages, or the announcement text for ChipBuilder. None played.

- NAND² by anywaymachines, planned for March 2027, https://store.steampowered.com/app/4984320. From relays and transistors to a RISC-V-style processor. The page says circuits are "simulated gate by gate, fast enough to run a whole processor live", and that players can write their own game for it.
- IT THINKS!, https://store.steampowered.com/app/5196330/. From NAND to a chip that recognises drawn shapes. Finished designs can be exported as pictures of the die.
- BitWise, https://store.steampowered.com/app/5195360. Starts with real circuit analysis of lamps and coils and ends with a stored program.
- ChipBuilder by laurentiurad, July 2026, https://select.supply/game/chipbuilder, Hacker News item 49108571. Browser puzzles from gates to a processor, then assembly.

Mine: the field is active. ChipBuilder appeared in July 2026 and NAND² is planned for 2027. All of them teach by building. None of the pages mentions anything like our "why" question.

### 13. Petzold's companion site for Code

Reference: Charles Petzold, https://codehiddenlanguage.com, companion to Code: The Hidden Language of Computer Hardware and Software, second edition, 2022.

Read: home page, chapter 0 page, start of the chapter 23 page.

It does: one page of interactive circuits per chapter. Chapter 23 builds the instruction decoder of a processor that runs a subset of the Intel 8080 instructions, and warns that "you might need to zoom out your browser window to see the whole monster circuit".

Mine: separate pages tied to a book, not one linked model. The remark about zooming out names the exact problem that a continuous zoom solves.

### 14. Digital Logic Sim

Reference: Sebastian Lague, Digital-Logic-Sim, https://github.com/SebLague/Digital-Logic-Sim.

Read: the short README. The download page on itch.io refused automated access, so what follows from there comes from search summaries only.

It does: a small logic simulator made for the video series "Exploring How Computers Work" (README). From search summaries: the user starts with a NAND gate and nests chips inside chips; an older version let the user look inside a chip while it runs; users have built processors and Snake with it.

Mine: a popular tool, but users supply the computer themselves.

## Group C. Whole computers in unusual materials that run games

### 15. Quest for Tetris

Reference: "Build a working game of Tetris in Conway's Game of Life", Code Golf Stack Exchange, question 11880, answered on 14 September 2017 by PhiNotPi, El'endia Starman, K Zhang, Blue, user45941 and others. https://codegolf.stackexchange.com/questions/11880. Code at https://github.com/QuestForTetris/QFT.

Read: the six answers through the official Stack Exchange data service. Parts 1, 2, 3 and 5 in full, parts 4 and 6 in part. The web page itself refused access.

It does:
- It stacks abstractions on purpose: Life cells, "OTCA metapixels" (blocks of 2048 by 2048 cells that act as one programmable cell), wires and gates, a processor, an assembly language, and a higher-level language named Cogol in which Tetris is written (part 1).
- The finished pattern is 2,940,928 cells wide and about 10.3 million cells high (part 1; part 5 gives 10.4 million).
- The processor is a 16-bit design with separate program and data memory and no central clock (part 4).
- The board can be read in memory addresses 10 to 31. The player makes a move by editing memory address 1 by hand. For people who want to play, the authors recommend a separate interpreter for the assembly language (part 1).

Mine: this is the most famous case of "the game runs because the lowest level runs". It also shows the cost: nobody plays it at that level. The levels are explained in six separate texts. A reader has no way to go from a cell to the line of code it serves, which is exactly the link we want to provide.

### 16. Computerraria

Reference: Xander Naumenko (misprit7), Computerraria, begun February 2023. https://github.com/misprit7/computerraria

Read: README in full, and the commit history for author and dates.

It does:
- A complete rv32i processor built from the wiring of the game Terraria, with 96 kB of memory, running at about 5 kHz (README, lines 26 to 45).
- That speed needs WireHead, the author's own accelerator for the game's wiring (line 39).
- Pong, written in Rust, runs "purely on the in-game cpu" (line 47).
- The processor is tested with the riscof compliance suite against the Sail reference model (line 162).

Mine: this is the nearest work to ours in the sense "a RISC-V machine whose visible logic really runs the game". It is a world to walk through, not a page that explains. The two engineering choices are worth copying: speed up the simulator without changing what the visible parts mean, and test the processor against an outside reference.

### 17. CHUNGUS 2

Reference: sammyuri, CHUNGUS 2, a processor in Minecraft. Article read: https://80.lv/articles/a-1hz-cpu-made-in-minecraft/

Read: the article. The videos were not watched.

It does: an 8-bit processor with a four-stage pipeline, 256 bytes of memory and a 1 Hz clock. It runs Tetris, Snake, Connect Four and others. The article says the programs in the video were sped up "by a factor of between a hundred and a few thousand times".

Mine: visible logic and playable speed pull against each other. The video solves this by speeding up time. Our page has to solve it with a slow-motion control and with more than one simulator.

### 18. Megaprocessor

Reference: James Newman, The Megaprocessor, 2016. http://www.megaprocessor.com. Stephen Cass, "The Megaprocessor Laughs at Your Puny Integrated Circuits", IEEE Spectrum, https://spectrum.ieee.org/the-megaprocessor-laughs-at-your-puny-integrated-circuits. Museum page: https://www.computinghistory.org.uk/det/43063/The-Megaprocessor/

Read: the project home page, the IEEE Spectrum article and the museum page.

It does:
- A 16-bit processor made of 42,300 hand-soldered transistors in seven frames, each two metres high (IEEE Spectrum).
- "Each logic gate indicates the state of its inputs and outputs with red LEDs", and so does every memory cell (IEEE Spectrum).
- The clock can be stopped or varied between about 1 Hz and 8 kHz, "fast enough to play Tetris" (IEEE Spectrum). The museum page gives a range from 0.01 Hz to about 20 kHz.
- Newman's reason: "we can't shrink down small enough to walk inside a silicon chip. But we can go the other way; we can build the thing big enough that we can walk inside it" (museum page).

Mine: this has the same teaching aim as our page, made in hardware. Every signal is visible and the clock runs from very slow to playable. Those two properties are a good target for us.

### 19. Tetris on a computer made of Tetris

Reference: "Tetris is Capable of Universal Computation", 2023, https://meatfighter.com/tetromino-computer/

Read: the contents page and the simulator page.

It does: logic gates made of falling tetrominoes, then functions, microcode and assembly, ending with "an implementation that runs Tetris on Tetris". The simulator uses stored lookup tables instead of dropping every piece.

Mine: the lookup table is another example of a shortcut that keeps the result of the lowest level.

## Group D. Teaching simulators for processors

### 20. Ripes

Reference: Morten B. Petersen, Ripes, https://github.com/mortbopet/Ripes. Paper: "Ripes: A Visual Computer Architecture Simulator", 2021 ACM/IEEE Workshop on Computer Architecture Education, pp. 1 to 8, doi 10.1109/wcae53984.2021.9707149 (record checked at Crossref).

Read: README in full. The paper was not read.

It does: shows RISC-V processors as pipeline diagrams, with caches, C and assembly compiled to machine code, and memory-mapped input and output. A browser build exists and is marked experimental.

Mine: a standard tool for the levels from C to the pipeline. In what I read it does not go down to gates.

### 21. DLSim 3

Reference: Richard M. Salter, John L. Donaldson, Serguei Egorov, Kiron Roy, "Circuit Modeling in DLSim 3", Workshop on Computer Architecture Education, 2009. https://www.cs.oberlin.edu/~rms/dlsim.com/docs/WCAE09a.pdf. Shorter paper: Salter and Donaldson, "Using DLSim 3: A Scalable, Extensible, Multi-level Logic Simulator", ITiCSE 2008.

Read: both in full. The second has one page of content.

It does: one environment from single gates to complete teaching processors. A component can be a "plug-in" written in Java, which hides its inside, or a "deep circuit", where a click shows a deeper diagram, down to gates. Arithmetic units were built both ways.

Mine: this states the trade between speed and visibility clearly, in 2009. Our page faces the same choice at every level.

### 22. An Interactive Gate-Level Simulator, by Robins

Reference: Gabriel Robins, "An Interactive Gate-Level Simulator of a Classical Von Neumann Architecture, as an Educational Aid for Introducing Novices to the Fundamentals of Computer Organization". https://www.cs.virginia.edu/~robins/papers/An_Interactive_Gate-Level_Simulator_of_a_Classical_Von_Neumann_Architecture.pdf. A screen in the paper is dated July 1988. I did not find the place of publication.

Read: sections 1 to 8.

It does: a text display of a machine with 9 registers, 4 buses and 40 gates, with a microcode interpreter and an assembler. The "gates" are switches that control transfers between registers, not logic gates. The control logic is ordinary code, since "the simulation has to end somewhere".

Mine: an early ancestor. Its closing remark applies to us as well: we should say clearly where our simulation ends.

### 23. CodeAPeel

Reference: A. Yavuz Oruc, Abdullah Atmaca, Y. Nevzat Sengun, A. Semi Yenimol, "CodeAPeel: An Integrated and Layered Learning Technology For Computer Architecture Courses", arXiv:2104.09502, version 4, November 2021.

Read: full text, except the reference list.

It does: one desktop program that aims at "a seamless bidirectional transition between compiler, assembly language, and machine layers" (section 3). It animates registers, memory, stack and a graphics screen while a program runs. The authors state that pixel-based screen programming is unique among such teaching tools (section 7).

Mine: the bottom level is machine code. It shows registers and memory, but not how a processor is built, and there are no gates. The word "layered" in its title should not be mistaken for our kind of zoom.

### 24. Other processor simulators

- emulsiV by Guillaume Savaton, https://github.com/ESEO-Tech/emulsiV (README read in full). A small RISC-V core in the browser. Each instruction is split into steps and moving data is animated. Mine: the clearest example of animating one instruction at a readable pace.
- SonicRV, Johannes Kepler University Linz, https://sonic-rv.ics.jku.at/ (page read). RISC-V processors written in VHDL are simulated with GHDL and shown as annotated block diagrams with waveforms, beside a stepping debugger for assembly programs.
- MTMC-16, Montana State University, 2025, https://mtmc.cs.montana.edu/ (announcement and discussion read at https://hn.svelte.dev/item/44683490; of the site, only the text and controls of the start page). A 16-bit teaching computer with a register display, a memory view, a game pad, Snake and an unfinished C compiler. The start page offers clock speeds from 1 Hz to 1 MHz and a button to step backwards. Mine: a close match in audience and in the idea of games as motivation, but no hardware levels.
- Jiri Jaros and others, "Web-Based Simulator of Superscalar RISC-V Processors", arXiv:2411.07721, 2024 (first page read only).
- Timothy Stanley and Mu Wang, "An Emulated Computer with Assembler for Teaching Undergraduate Computer Architecture", Workshop on Computer Architecture Education, 2005 (first part read). An 8-bit computer in a general logic simulator, with every register and control line shown.
- SIM-PL, A. van Inge, University of Amsterdam, manual of 2016 (first pages read). Hierarchical circuits up to complete processors, with a program editor.
- The Visible Computer: 6502, Software Masters, 1984 manual for the Commodore 64 (introduction and contents read). A slowed-down 6502 "opened up for close inspection".

### 25. Smaller browser pages

- Semicolony, "Hack CPU emulator: from NAND gates to a running program", https://toolkit-v2.pages.dev/simulators/nand-cpu (page read). On one page: assembly, 16-bit machine words, processor state, memory and a screen, and below that the arithmetic unit "computed through 654 NAND gates". The page mentions both a gate-level and an arithmetic version of the unit and tests that they agree. It is marked "Drafted with AI. Not yet reviewed by hand". Mine: four levels side by side on one page, but not nested, and the gate view appears to be a separate exercise.
- ReidWilliams, from-machine-to-code, https://github.com/ReidWilliams/from-machine-to-code (README read). Explorable gates up to a tiny processor. The outline is unfinished.
- BMEN90033 week 10, "Apple 1 CPU" (page read). Course slides that go from a decoder widget to an embedded Visual 6502 with a listing.
- a-c-rosenfeldt, CPU-simulator, https://a-c-rosenfeldt.github.io/CPU-simulator/public (page read). Transistor physics for a 6502-style chip, in progress.
- EPFL, ChipExplorer3D, https://www.epfl.ch/labs/esl/chipexplorer3d/ (page read). A 3D viewer for chip layouts aimed at children. No simulation.
- Visualizing Logic Circuits, Python for Fun, https://www.openbookproject.net/py4fun/logicPygame/logicPygame.html (most of the page read). Circuits from NAND gates to a 4-bit counter. The user chooses how many layers to see when starting the program, and hidden layers keep running. The author writes that it "reminds me a bit of using the zoom feature on map programs".
- Chips and Code, https://github.com/durasj/chipsandcode (README read). A browser version of the first week of Nand2Tetris.

## Group E. Works about the zoom itself

### 26. Life Universe

Reference: saharan (shr), "Life Universe: A Technical Explanation", 10 April 2023. https://blog.oimo.io/2023/04/10/life-universe-en/

Read: the article in full. The work itself was not opened.

It does:
- It shows Conway's Game of Life built from Game of Life cells, without end in both directions, in real time and with consistent state at every level.
- At most two levels are drawn at any time. The state of a cell is worked out from the levels above it, and new upper levels are created only when the user zooms or moves far enough to need them. The patterns themselves are stored in about 4 MB of data.
- A block of cells that is too small to see is drawn with a colour computed from the number of live cells in it, so the change from cells to blocks is gradual. This also reduces moiré patterns.

Mine: this is the best example I found of a zoom with no cut over a live system. The rule "draw at most two levels, and make the average of the lower level equal the look of the upper level" is directly useful for our renderer.

### 27. Up and Down the Ladder of Abstraction

Reference: Bret Victor, "Up and Down the Ladder of Abstraction", October 2011. https://worrydream.com/LadderOfAbstraction/

Read: the start in full, the rest by text search for the passages on moving between levels.

It does: argues that insight comes from moving between levels. Victor writes that this movement is "where the deepest insights are born", which is "in the transitions between them" and not at any one level. Pointing at a place in the abstract view should lead to the concrete case behind it.

Mine: this is the best argument in print for why the links between levels matter more than the levels. It supports the click on a pixel as an entry point.

### 28. An Interactive Learning Environment for VLSI Design

Reference: Jonathan Allen and Christopher J. Terman, "An Interactive Learning Environment for VLSI Design", Proceedings of the IEEE, vol. 88, no. 1, January 2000, from p. 96. https://people.csail.mit.edu/cjt/ProcIEEE-Jan-00.pdf

Read: sections I to III and the start of section IV, about 60 percent of the text.

It does: every figure of a schematic or a layout in the text is a live window into the design tools. A reader can edit a layout in place, extract its circuit and simulate it (section III).

Mine: an early case of layout, circuit and simulation linked inside a web document. It covers the bottom levels only.

### 29. Static "powers of ten" pictures of a chip

The NISE Network poster "Zoom Into a Computer Chip" (https://www.nisenet.org/sites/default/files/ZoomComputerChip_Poster_May10.pdf, text read) goes from a laptop through the motherboard and the processor to the electrode and the insulating layer of a single transistor. It is a fixed picture with a paragraph for each scale. My queries for "powers of ten of a computer" led to works of this kind and to nothing live.

## What this means for our claims (mine)

These points are my reading of the entries above.

Claims to avoid, because an earlier work already does it:
- Added in review: first continuous zoom from a running game to a transistor (From Gate to Game; Nothing but NAND).
- Added in review: first page that lets you click a pixel and shows the source line, instruction, gate and transistor behind it (From Gate to Game, for the one clock cycle of the write).
- Added in review: first page where time slows down as you zoom into a running processor (Nothing but NAND).
- First live zoom from a processor to gates in a browser (entries 1 and 2).
- First page that shows source code, machine instructions and a live simulated RISC-V pipeline together (entry 1).
- First continuous zoom into a RISC-V processor (entry 2).
- First screen picture produced in a browser by simulated transistors taken from a chip layout (entry 3). Its featured chips include a game console replica, although I did not see one run.
- First whole computer with its own language, compiler and games (entries 7, 8, 15).

Claims that the evidence so far would support, if worded as "we found no earlier work that":
- Corrected in review: this list began with "joins the running game, its source line, its machine code, the processor, the gates and the transistors in one continuous live zoom". From Gate to Game does that, so the claim is withdrawn.
- answers "why is this pixel lit" across time, over several earlier instructions back to a key press, and across those levels;
- checks each claimed cause by running the machine again without it.

The last two should be compared with the results of the cluster on "why" questions before we rely on them.

## Ideas worth borrowing (mine)

- Decide what to draw by size in pixels, and draw the inside of a part in place inside its outline (entry 2).
- Draw at most two levels at a time, and give the upper level a colour equal to the average of the lower one, so there is no visible switch (entry 26).
- Record every wire at every cycle, or enough to rebuild it, so that the reader can move back in time (entry 1). The "why" trace needs the same record.
- Use "light everything that feeds this" as the first and simplest form of the "why" view (entry 1).
- State on the page which level drives the game and which levels are recomputed beside it. Check in tests that they agree (entries 1, 2, 5, 8 and 25).
- Put named overlays with live values on the chip layout, so that the reader keeps the names while passing from blocks to transistors (entry 6).
- At the transistor level, process only wires that may have changed, and let unconnected groups keep their value (entries 3 and 6).
- Test the processor against an outside reference, such as the RISC-V compliance tests (entries 1 and 16).
- Offer a clock from about one cycle per second up to full speed, and show a value on every signal (entry 18).

## Not covered

- I ran nothing. All statements about behaviour come from documents and source code.
- Statements that a work lacks something rest on text searches of its source or on its documents. A second check of two entries found features I had missed at first (the debugger page and NES circuit in entry 1, the small Pong in entry 5), so other entries that I know only from a README may also do more than I report.
- Links: on 23 December 2026 all web addresses in this file loaded, except the Code Golf page, which refuses automated access. The GitHub pages could not be loaded from my environment, but every repository answered a git query.
- Not read because the download was refused or failed: the 2024 Communications of the ACM article on Nand to Tetris, the itch.io page of Digital Logic Sim, one ASEE paper on a teaching tool for processor microarchitecture (nemo.asee.org, paper 45381), a paper at core.ac.uk (345078969), and a project poster on the i281 processor of Iowa State University.
- Not read for lack of time: the documentation of MTMC-16, the Ripes paper, the Nand2Tetris and Petzold books, the later sections of the Allen and Terman paper, the remaining DLSim papers, and the Tiny Tapeout Explorer pages for single designs beyond the Atari one.
- No videos were watched. This matters most for CHUNGUS 2, Digital Logic Sim and the Megaprocessor.
- Searches were in English only. App stores, museum exhibits and university course pages behind a login were not searched.
- Transistor simulators, chip layout tools and "why" debugging are treated only where they touched this cluster. Other notes cover them.

## Search log

All queries were run in the standard mode of the search tool, in this order. "Nothing relevant" means nothing for this cluster.

1. `interactive zoom through the levels of a computer from application to transistor zoomable computer web page` (nothing relevant: zooming user interfaces and patents)
2. `"powers of ten" of a computer interactive visualization software to transistors zoom processor gates live simulation` (only static or film-like pages)
3. `click a pixel trace back through program instructions gates transistors why is it lit whole computer simulation game browser` (whole-project query; only pixel history tools for graphics cards)
4. `Schocken Nisan "Nand to Tetris" building a modern computer system from first principles Communications of the ACM`
5. `nand2tetris web IDE online hardware simulator CPU emulator VM emulator Jack compiler browser github David Souther`
6. `NandGame build a computer from scratch browser game levels relay nand ALU processor assembler stack machine`
7. `Turing Complete game Steam LevelHead build computer from NAND gates assembly program own architecture`
8. `MHRD game Steam Funghisoft hardware design CPU from NAND`
9. `Charles Petzold Code Hidden Language companion website interactive animated CPU 8080 circuits codehiddenlanguage.com`
10. `Quest for Tetris Conway's Game of Life working Tetris computer Code Golf Stack Exchange QFT assembly Cogol varlife`
11. `Ripes graphical processor simulator RISC-V datapath visual computer architecture education paper Petersen`
12. `Sebastian Lague Digital Logic Sim github exploring how computers work game snake built from nand gates`
13. `Minecraft redstone computer runs Tetris or Minecraft CHUNGUS 2 sammyuri CPU assembler github`
14. `Terraria RISC-V computer computerraria rv32i built in Terraria wiring runs pong rust`
15. `Megaprocessor James Newman discrete transistor computer LEDs plays Tetris Centre for Computing History`
16. `Show HN interactive full computer simulation in the browser from transistors to running game, zoom into CPU gates, every level live` (whole-project query; led to Simten and ChipBuilder, and to MSAP-2 and Mvidia, a game about building a graphics processor; I read only summaries of the last two and do not describe them above)
17. `explorable explanation "how a computer works" seamless zoom from screen to CPU to logic gates to transistors infinite canvas RISC-V web` (whole-project query; led to from-machine-to-code)
18. `multi-level computer simulator education transistor gate register transfer instruction high-level language linked views same program all levels simultaneously visualization` (nothing relevant)
19. `Tetris running on gate-level simulation of a CPU in the browser visible gates schematic live` (led to Wojtowicz, Robins, tt09, GateBoy, Semicolony and the Tetris-on-Tetris computer)
20. `"from application to transistor" OR "from transistor to application" interactive visualization of a computer web demo` (phrase not found; led to ChipExplorer3D and Allen and Terman)
21. `Show HN 2026 whole computer built from scratch in browser: CPU, compiler, language, game, watch every gate switch while you play` (whole-project query; led to Ember and MTMC-16)
22. `Life Universe oimo saharan infinite zoom Game of Life recursive OTCA metapixel seamless web`
23. `emulsiV visual RISC-V simulator browser animated datapath Savaton teaching`
24. `MetalNES transistor level NES simulation play games Icer Addis github visual schematic zoom`
25. `DLSim 3 multi-level logic simulator computer organization course transistor to CPU Salter Donaldson`
26. `Bret Victor "Up and Down the Ladder of Abstraction" interactive essay systematic approach zoom levels`
27. `"transistors to Tetris" OR "transistor to Tetris" interactive simulation computer build browser` (nothing new)
28. `interactive 3D zoom into computer chip from laptop to die to standard cells to transistors live running program visualization website semantic zoom` (whole-project query; static posters and layout viewers)
29. `transistor-level simulation RISC-V processor in browser chip layout GDS animated switching run program WebGL` (led to Tiny Tapeout Explorer and SonicRV)
30. `Montana MiniComputer MTMC-16 Carson Gross teaching computer browser games pattern compiler assembly visual computer paper`
31. `"The Visible Computer" 6502 Apple II teaching software animated registers 1982 Software Masters`
32. `cross-level debugging teaching tool links source line to assembly to datapath to logic gates same execution browser student "full stack" computer architecture visualization paper` (led to CodeAPeel)
33. `Megaprocessor James Newman 42,300 transistors 10,000 LEDs Tetris clock speed 256 bytes RAM IEEE Spectrum`
34. `CHUNGUS 2 sammyuri Minecraft redstone CPU 1Hz Tetris Snake article specifications`
35. `explain why a pixel is lit: causal trace from screen output through CPU instructions and logic gates back to key press, educational simulator with counterfactual re-run` (whole-project query; nothing with a trace or a re-run)
36. `website scroll to zoom from running video game down into CPU, registers, adder, logic gates and transistors, all simulated live, open source WebGL project` (whole-project query; nothing new)
37. `"every level of abstraction" computer simulation one page source code compiler assembly CPU gates transistors synchronized live visualization playable game nand2tetris inspired 2025 2026` (whole-project query; only course texts)
38. `Nand2Tetris Hack computer visualizer Pong gate level live view HDL chips drill down animated browser project` (led to Kuss's Nand and Chips and Code)
39. `software-to-silicon explorable explanation line of code to transistor switching interactive walkthrough chip layout standard cells educational site` (nothing relevant: articles on chip design flows)
40. `"Google Maps" style zoom interface for a CPU or logic circuit simulator, semantic zoom into nested chips down to NAND gates, live values` (led to Visualizing Logic Circuits)
41. `zoomable processor schematic browser "zoom in" gate-level CPU running Tetris or Snake live nets lit up deep zoom hierarchical circuit viewer github` (led to Bycroft's CPU simulation)
42. `Digital Logic Sim Sebastian Lague view inside chip while simulating nested chips display snake game CPU community built 2025`
