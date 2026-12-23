# What already exists

Checked on 23 December 2026. The detailed notes, with every source and what was read of it, are in the folder
`prior_work/`.

## The answer

The zoom already exists. From Gate to Game (October 2026) goes without a cut from a pixel of a running game to the
source line that drew it, the machine instruction, the processor, one logic gate and one transistor. Nothing but NAND
(December 2026) goes from a running game into one chip with all its wires drawn, down to a transistor, and time slows
as you go in. We must not call the zoom new, nor the idea of tying time to it.

Part of the "why" exists too. From Gate to Game lets you click any pixel and shows the instruction, the gate and the
transistor behind it, within one tick of the processor's clock. Afterimage follows a pixel back through earlier
instructions on a simulated processor, and runs the program again with a change that you make by hand. From Switch to
CPU explains why any wire has its present value.

What we did not find in 191 searches is one system that does all of the following: start at a lit pixel, go back over
many instructions to the key press, show each step as source line, instruction, gates and transistors, and test each
step by running the machine again without it. We also did not find a whole computer whose transistors are taken from
its drawn chip layout and then run its own compiled game.

How sure are we? This is our judgement, not a fact from a source. We are fairly sure about the automatic test of every
step, because even the closest works do not try it. We are less sure about the rest. The four closest works are all from the
last three months, and the first round of searches missed two of them. New ones appear every few weeks. So the
strongest wording we can defend is "we did not find it in 191 searches". We should never write "new" or "first".

## The closest works

"What it does" comes from the sources. "Overlaps" and "differs" are our own reading of them.

| Work | What it does | Overlaps with ours | Differs from ours |
|---|---|---|---|
| [From Gate to Game](https://github.com/davisbuilds/oneshots/tree/main/runs/gate-to-game), 2026 | One page with its own processor of 1,753 gates, language, compiler and brick game | The whole zoom; click a pixel and see its source line, instruction, gate and transistor | Explains one clock tick only; no key press as a cause; no test of causes; no chip layout |
| [Nothing but NAND](https://github.com/Rektoooooo/nothing-but-nand), 2026 | A game console of 12,989 gates on one wired chip, picture memory included | Zoom while the game runs; layout; time slows with the zoom; path from the clock to a pixel; a broken chip compared with a healthy one | The page picks the pixel; the path stays in one clock tick; no source language; transistors are drawn, not simulated |
| [From Switch to CPU](https://github.com/OrelMag/MOSFETtoRISCV), 2026 | A course from the transistor to a RISC-V processor that runs compiled Python | Blocks open as you zoom; "Why?" on any wire; removes each part of a small block to see what fails | Parts of a course, not one zoom from a game; "Why?" covers the present moment and starts at a wire |
| [Afterimage](https://github.com/mertkanibir/afterimage), 2026 | A debugger that runs a simulated RISC-V processor backwards | Click a pixel, go back through instructions, change something, run again, compare pictures | The user must guess the change; no gates, no zoom, no language above assembly |
| [Silicon](https://github.com/PauLopNun/silicon), 2026 | An 8-bit computer of 2,603 gates with its own language, compiler and maze game | Zoom from the processor to single gates while the game runs; break a gate and see the game fail | Stops at gates; screen and program are outside the zoom; no "why" |
| [NAND-16](https://somethingbig.ai/computer), 2026 | A computer of 277,248 gates that runs a falling-blocks game | The same kind of game on gates; every pixel has a place on the chip that you can fly to | Tells where a pixel is stored, not why it is lit; no transistors; assembly only |
| [Simten](https://github.com/simtenHQ/simten), 2026 | A RISC-V computer in the browser that runs compiled C and opens down to gates | Source next to instructions; steps back in time; lights all that feeds a part | Opens step by step; no transistors; no question from a pixel |
| [PC](https://github.com/abdivasiyev/pc), 2026 | A RISC-V computer with a calculator that follows a key press to the screen | One key press told through every layer | Forward only, along fixed stations; one addition in gates; you click from view to view |
| [smolcpu simulator](https://github.com/starhopp3r/smolcpusim) and [Tiny Tapeout Explorer](https://github.com/znah/tiny_explorer), 2026 | Take the transistors out of real chip layout files and run them in the browser | Transistors from a layout, live | Only the chip can be zoomed; no "why" |
| [Pernosco](https://pernos.co/about/screenshots/), undated | A debugger for recorded Linux programs | Click a pixel and follow its data back to instructions and source lines | Nothing below the instruction; no test by running again |
| [Whyline](https://faculty.washington.edu/ajko/papers/Ko2008JavaWhyline.pdf), 2004 and 2008 | Lets programmers ask "why did" and "why didn't" about what they see | Questions from the picture; an answer can end at a key press | Reads a recording and tests nothing; no hardware |
| [Cleve and Zeller](https://www.st.cs.uni-saarland.de/papers/icse2005/p88-cleve.pdf), 2005 | Finds the variables that made a program fail | Tests every link by changing it and running on | Needs one good and one bad run; no pixel; no hardware |

## What was read

| Kind of source | In full | In part | Known but not read |
|---|---|---|---|
| Papers and theses about works like ours | 29 | 28 | 19 |
| Patents about works like ours | 2 | 6 | 3 |
| Sources on layout rules, memory cells and displays | 13 | 16 | 6 |

The table above names twelve programs and one paper. Six of the programs were run: From Gate to Game, Nothing but NAND,
Silicon, PC, the smolcpu simulator and Tiny Tapeout Explorer. The other six are known from their documents and code only.

Eight works were checked a second time at the source: From Gate to Game, Silicon, NAND-16, From Switch to CPU, PC,
Simten, Pernosco and Whyline. The facts we checked held for six. The notes on From Gate to Game and From Switch to CPU were
second-hand and incomplete. They are corrected, and the changes are marked in the notes.

The largest gap: the manuals of the commercial tools for finding faults in chip designs are not public. They are the most likely
place for something we missed. Most searches were in English.

## Searches

The five notes files list 176 web searches and 4 on Hacker News. Of these, 35 were about layout and displays and are not
counted in the 191. Another 46 were run for this page. GitHub's search over project descriptions found what the web
search had missed.

Web search:

1. `"Powers of Ten" for a computer: scroll from one pixel of a game down to the instruction, the gate that flipped and one transistor, NAND CPU with own compiler, web page` (nothing relevant)
2. `emulator that explains any pixel: "which button press" caused this pixel, rewind and re-run without the input, provenance of game state back to controller input` (nothing that does it)
3. `bachelor thesis OR student project visualisation of a complete computer across abstraction levels, zoom from application through assembly and CPU to logic gates and transistors, interactive demo` (older teaching tools; none does it)
4. `talk "whole stack" visible from pixels to transistors live system demo Strange Loop OR "LIVE workshop" OR SPLASH see inside entire computer causality "why" every layer` (nothing relevant)
5. `画面のピクセルからトランジスタまで ズーム CPU シミュレータ ブラウザ 自作CPU 自作コンパイラ ゲーム 論理ゲート 可視化` (nothing that does it)
6. `vom Spiel bis zum Transistor: kompletter Computer im Browser simuliert, stufenlos hineinzoomen, eigener Prozessor, Compiler, Logikgatter live` (only emulators)
7. `"click a pixel" trace back to the instruction that wrote it reversible RISC-V OR 6502 OR Game Boy emulator browser WebAssembly fork timeline compare frames` (rr-dataflow)
8. `AI built entire computer from NAND gates in one HTML file, scroll to zoom in from game to transistor, [two product names left out] one-shot demo 2026` (a thread on NAND-16)
9. `interactive page break one gate of a running NAND gate computer and see what happens to the game, zoom into the chip, compare with a healthy copy beat by beat` (nothing relevant)
10. `"why is this pixel" lit OR on simulated computer trace back store instruction source line logic gates key press counterfactual replay` (nothing relevant)
11. `从游戏画面一直放大到晶体管 自制CPU 自制编译器 浏览器 模拟 与非门 像素 为什么亮 可视化` (nothing that does it)
12. `cross-layer causality explanation from program source to gate-level netlist, counterfactual re-simulation of a claimed cause, hardware software co-debugging provenance` (RootCanal)

GitHub repository search. The number is the count of hits; of long lists only the first 20 were looked at:

1. `zoom pixel transistor nand cpu game` (0)
2. `zoom from pixel to transistor` (0)
3. `nand cpu zoom browser game compiler` (1, Silicon)
4. `powers of ten computer zoom gates` (0)
5. `nand transistor zoom game cpu in:readme created:>2026-01-01` (20)
6. `zoom "down to a single transistor" in:readme` (5)
7. `zoom "down to the transistor" cpu in:readme` (10)
8. `"why is this pixel" in:readme` (5, found Afterimage)
9. `pixel gate transistor "key press" trace cpu simulator in:readme` (2)
10. `"from pixels to transistors" in:readme,description` (0)
11. `"from transistors to" game cpu simulator zoom in:readme,description` (2)
12. `counterfactual pixel cpu emulator "without" cause trace in:readme` (80)
13. `"click a pixel" emulator trace instruction in:readme` (5, Afterimage)
14. `"click any pixel" cpu OR emulator OR gates in:readme` (441)
15. `pixel provenance emulator framebuffer "last writer" in:readme` (5)
16. `"every pixel" "nand gate" zoom in:readme created:>2026-06-01` (9, found Nothing but NAND)
17. `explain pixel causal chain emulator "button" in:readme created:>2025-06-01` (132)
18. `"what caused" pixel cpu time travel debugger game in:readme` (48)
19. `continuous zoom transistor cpu simulator in:readme created:>2025-01-01` (69)
20. `semantic zoom cpu gates transistors in:readme` (48, found NANDscope)
21. `"why" pixel lit gates transistors cpu game zoom in:readme created:>2026-06-01` (16)
22. `"follow a signal" OR "follow the signal" gates pixel transistor in:readme` (993)
23. `"one zoom" OR "single zoom" game transistor cpu in:readme created:>2025-01-01` (653)
24. `"compiler" "nand gates" "transistors" zoom game browser in:readme created:>2026-06-01` (0)
25. `"tetris" OR "snake" "riscv" OR "risc-v" "gate level" zoom browser transistors in:readme` (66, PC)
26. `"without the key press" OR "without that key press" OR "remove the input" emulator re-run cause in:readme` (153,736, nothing relevant)

Hacker News search, none relevant: `zoom into a computer transistor`, `pixel to transistor`, `nand gates game browser`,
`zoomable cpu`, `simulated computer zoom gates`, `from transistors to tetris`, `gate-level computer browser`,
`every gate simulated`.
