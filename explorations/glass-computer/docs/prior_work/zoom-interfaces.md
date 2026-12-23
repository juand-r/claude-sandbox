# Zooming across levels, and tying time to zoom

Prior-work notes, 23 December 2026. All web pages were read on that day.

Each entry has a reference line, "Read" (exactly what was read and how), "It does"
(facts from the source, with their place) and "Mine" (my own inference, not in the
source). "Second-hand" means read through a tool that returns an account of the page,
not the page itself. The first reader ran no live project. A reviewer checked these notes on
the same day and ran two of them; what changed is marked "Corrected in review" or "Added in
review".

Contents: 1 answers, 2 camera path formulas, 3 time and zoom, 4 closest projects,
5 sources on time and zoom, 6 zooming interfaces, 7 maps of code, 8 views of hardware,
9 not read or blocked, 10 reading status, 11 search log.


## 1. Answers

### Is the whole project already done?

In outline, yes, several times by autumn 2026. "From Gate to Game" zooms without a cut
from a pixel of a running game to one transistor, with its own processor, language,
compiler and game. "NAND-16" (somethingbig.ai) runs a falling-blocks game on 277,248
simulated gates and flies from a screen pixel to the latch that stores it. "Silicon" has
its own compiler and lets you break a gate and watch the game go wrong. Section 4 has the
details.

What I did not find in anything I read, after 31 searches:

- a pixel followed back through the program to the key press that caused it;
- each claimed cause checked by running the machine again without it;
- one chip layout at true scale, with transistors simulated from that layout, joined to
  the running game.

Corrected in review: the list had a fourth point, "time tied to zoom by a continuous rule on a
running processor". That is wrong. "Nothing but NAND" (section 4), which these searches missed,
has such a rule. It also draws one routed chip with the processor, the program and the picture
memory of the running game on it. So of the third point only the simulation of transistors taken
from the layout is left: its transistors are drawn from the state of the gates.

"Not found" is weaker than "new". Several of these projects were read only in part.

### Has anyone coupled spatial zoom with time zoom in an interactive visualisation?

Yes. We must not claim to be first.

| who | when | how time follows zoom |
|---|---|---|
| Life Universe (saharan) | 2022 | continuous. Simulation speed is proportional to view size to the power 1.3735, at every depth. Read in its code |
| terra (miran248) | 2026 | continuous, but only a factor of two and the other way round: time slows as you zoom out. Second-hand |
| Hanson, Fu, Wernert | 2000, 2003 | stated as a principle: time scale should track space scale. Interactive astronomy system |
| Nothing but NAND | 2026 | continuous, on a running game computer: gate delays per second are interpolated between fixed points, logarithm against logarithm, as the view gets smaller. Read in its code and measured. Added in review |
| From Gate to Game | 2026 | one step: past the pixel level the processor stops, and it resumes when you come back out. Confirmed in review, in its code and by running it |
| Silicon | 2026 | one step, as a side effect: when gates come into view it changes to a slower engine |
| NAND-16 (twelveand0) | 2026 | only in the guided tour, where each stop sets a speed |
| Igarashi and Hinckley | 2000 | the same law, scale times speed is constant, but for scrolling speed and not for simulated time |
| Le Muzic and others | 2015 | time zoom is a separate control, not tied to spatial zoom |

The nearest precedents are Nothing but NAND, which does this on a processor that runs a game,
and Life Universe, because it is also a machine that computes, and because zooming in shows the
faster machinery underneath, slowed to a speed you can watch.

Corrected in review: these notes first said that no continuous rule of this kind was found on a
processor that runs a program. Nothing but NAND has one, so we can claim nothing here.


## 2. Camera path formulas

### van Wijk and Nuij 2003

Jarke J. van Wijk and Wim A.A. Nuij, "Smooth and efficient zooming and panning", IEEE
Symposium on Information Visualization 2003, pp. 15-23.
https://vanwijk.win.tue.nl/zoompan.pdf

Read: full text, all 8 pages with both appendices. Equations (6) to (18) were compared
with the rendered pages, because text extraction spoils them.

Setting. A view has centre c = (c_x, c_y) and width w, in world units. The camera moves
along the straight line from c0 to c1. u is the distance travelled along that line, s the
length of the path in the paper's measure, t is time. A dot means d/ds.

```
(1)  (x', y') = ( (x - c_x)/w , (y - c_y)/w )          world to screen
(2)  (x, y)   = ( c_x + w x' , c_y + w y' )            screen to world
(3)  s = V t ,   t in [0, S/V]
(4)  c(s) = c0 + ( (c1 - c0) / ||c1 - c0|| ) u(s) ,   u0 = 0 ,  u1 = ||c1 - c0||
(5)  u(0) = u0 ,  w(0) = w0 ,  u(S) = u1 ,  w(S) = w1
(6)  ds^2 = (rho^2 / w^2) du^2  +  (1 / (rho^2 w^2)) dw^2
(7)  rho^2 (du/ds)^2  +  (1/rho^2) (dw/ds)^2  =  w^2
(8)  u'' - 2 u' w' / w = 0
     w'' + rho^4 u'^2 / w - w'^2 / w = 0               (primes here mean d/ds)

(9)  for u0 != u1 and s in [0, S]:
     u(s) = (w0/rho^2) cosh(r0) tanh(rho s + r0) - (w0/rho^2) sinh(r0) + u0
     w(s) = w0 cosh(r0) / cosh(rho s + r0)
     S    = (r1 - r0) / rho
     r_i  = ln( -b_i + sqrt(b_i^2 + 1) ) ,   i = 0, 1
     b_i  = ( w1^2 - w0^2 + (-1)^i rho^4 (u1 - u0)^2 ) / ( 2 w_i rho^2 (u1 - u0) ) ,  i = 0, 1

     for u0 = u1 (boxed in the paper, no number):
     u(s) = u0
     w(s) = w0 exp(k rho s)
     S    = |ln(w1/w0)| / rho
     k    = -1 if w1 < w0, otherwise 1
```

Formulas without a number, and the derivation in appendix 2 (numbers as in the paper):

```
V_RMS^2 = V^2 ( u'^2 / w^2 + w'^2 / (6 w^2) )          section 3, primes mean d/ds
        equal to (6) when rho = 6^(1/4)

for ds^2 = E du^2 + G dw^2 ,  E = rho^2/w^2 ,  G = 1/(rho^2 w^2) :          section 4
u'' + (E_u/2E) u'^2 + (E_w/E) u' w' - (G_u/2E) w'^2 = 0
w'' - (E_w/2G) u'^2 + (G_u/G) u' w' + (G_w/2G) w'^2 = 0          these give (8)

(10) the boundary conditions (5) ,  (11) = (7) ,  (12) = (8)
(13) u' = w sin(2 beta) / rho
(14) w' = w rho cos(2 beta)            so  rho s + r0 = ln tan(beta)
(15) w(s) = A / cosh(rho s + r0)
(16) u(s) = A tanh(rho s + r0) / rho^2 + B
     A = w0 cosh r0 = w1 cosh r1 ,   r1 = r0 + rho S
     B = u0 - (w0/rho^2) sinh r0 = u1 - (w1/rho^2) sinh r1
(17) w1 cosh r1 - w0 cosh r0 = 0
(18) w1 sinh r1 - w0 sinh r0 = (u1 - u0) rho^2
```

Meaning of the constants (sections 3 and 6):

- V is the speed along the path. rho sets the trade between zooming and panning: a high
  rho zooms out more, a low rho pans more.
- rho = 6^(1/4), about 1.565, makes the measure equal to the root mean square speed of the
  picture on the screen.
- In a study with 26 users, colleagues and students, on a height map of Mars, the mean
  choice was V = 0.90 (standard deviation 0.43) and rho = 1.42 (0.47). 1.42 is
  significantly below 1.565. The spread is wide, so they advise a user setting.

Simpler path from section 4 (zoom out, pan, zoom in; boxed, no number):

```
w_m = max( w0 , w1 , rho^2 (u1 - u0) / 2 )
s_A = ln(w_m / w0) / rho ,   s_B = s_A + rho (u1 - u0) / w_m ,   S = s_B + ln(w_m / w1) / rho
u(s) = u0                              w(s) = w0 exp(rho s)             for 0   <= s < s_A
u(s) = w_m (s - s_A) / rho + u0        w(s) = w_m                       for s_A <= s < s_B
u(s) = u1                              w(s) = w_m exp( rho (s_B - s) )  for s_B <= s <= S
```

Other facts: the path is part of an ellipse in the (u, w) plane (section 4). Section 5
recomputes the path in every frame from the current view and the target, which is allowed
because the best path is unique, and takes the time step as the average of the last five to
ten frames. Section 3.2 assumes that every part of the picture is equally interesting at
every scale. Section 7 names gentle starts and stops as future work: with (3) the camera
starts and stops at full speed.

Mine:

- The logarithm in (9) loses precision when zooming far out. I tested it with rho = 1.42
  and u1 - u0 = 0.3 of the final view. Zooming out by 10^6 is still fine, by 10^7 it ends
  about 1 percent off, and by 10^8 it fails (S becomes infinite in JavaScript). These forms
  are the same curve and stay exact up to at least 10^10:

```
r_i  = -asinh(b_i)
u(s) = u0 + (w0/rho^2) sinh(rho s) / cosh(rho s + r0)          exact at the start
w(s) = w0 cosh(r0) / cosh(rho s + r0)

with q = S - s, the same curve measured from the far end:
u    = u1 - (w1/rho^2) sinh(rho q) / cosh(rho q - r1)          exact at the target
w    = w1 cosh(r1) / cosh(rho q - r1)
```

- Checks: 20,000 random cases. (9) ends at the target, (7) holds to 2 parts in 10^8, and
  the forms above agree with each other to 3 parts in 10^12 of the view width.
- Our whole range is only about 330 to 1 (a die about 13,300 lambda wide, a transistor
  view about 40 lambda wide), so the logarithm form would also work. The other form costs
  nothing.
- Flight times at rho = 1.42, V = 0.9: whole chip to one transistor 4.7 s; between two
  transistors 8,000 lambda apart 9.4 s; from one gate to its neighbour 1.1 s. The long one
  will feel slow. V = 1.8 is about two standard deviations above the mean choice in the study.
- Appendix 2 prints sin 2b = tan b / (1 + tan^2 b). The correct identity has a factor 2 on
  the right. The results in (9) are not affected.
- The d3 library (d3-interpolate 3.0.1, src/zoom.js, read in full) uses the logarithm form
  of (9) with rho = sqrt(2). It treats a move as a pure zoom when the squared distance is
  below 1e-12 in world units, whatever the view width. Our own test for "no pan" should
  compare the distance with the view width.

### Reach and North 2018: what to do when the user interrupts

Andrew McCaleb Reach and Chris North, "Smooth, Efficient, and Interruptible Zooming and
Panning", arXiv:1801.09358v1, 29 January 2018, 13 pages.

Read: full text.

It does:

- Shows that the path of van Wijk and Nuij jumps in speed at the start, at the end and at
  every change of target (sections 1 and 7).
- Uses plain hyperbolic geometry: view height v with w = rho^2 v, cost ds = |dx| / v
  (equation 2). It gives the path in the asinh form, "reformulated to decrease numerical
  error" (equations 4a to 4j).
- Replaces the fixed flight by a filter: in every frame, step along the best path towards
  the current target (section 8). In frames of length T:

```
(15)   y[i] = gerp( y[i-1], x[i], b ) ,  b = alpha T          a fixed share of the way
(16a)  y[i] = geo( y[i-1], x[i], s[i] )                       the same with a speed limit c
(16b)  s[i] = T min( c, alpha S[i] )
(16c)  S[i] = dist( y[i-1], x[i] )
```

  x is the target view, y the shown view, geo(a, b, s) the point at distance s along the
  best path from a to b, and gerp(a, b, k) = geo(a, b, k dist(a, b)). One stage with a speed
  limit followed by three without gives smooth motion even when interrupted. Their demo uses
  c = 1 per second for the first stage and alpha = 6 per second for all four (section 8.2).
- (15) swings for b > 1 and is unstable for b > 2 (section 8.3).
- Offers world/screen diagrams: time across, screen position up, one line per world point.
  The slope of a line is speed on the screen (section 6).

Mine:

- Use this for our camera. Wheel, pinch, drag and "take me there" all just move the target,
  and the camera follows, so an interrupted flight never jerks.
- Section 4.1 prints that their distance is rho^2 times that of van Wijk and Nuij. My
  numbers give rho times (at rho = 1, 1.42 and 2), and so does a pure zoom, ln r against
  (ln r)/rho. So a speed limit c in their units equals V = c/rho.


## 3. Time and zoom: rules found, and one to start from

Rules found, with w the view width and "rate" the simulated time per second of viewing:

- rate proportional to w: my reading of Hanson, Fu and Wernert, who say that time scale should "track" space
  scale. They give no formula in the parts I read (section 5).
- rate proportional to w to the power p, p = ln(35328) / ln(2048) = 1.3735: Life Universe.
  35,328 is the number of small steps in one big step, 2,048 the number of small cells
  across one big cell. So every level looks equally fast. One step takes about 12 s when two cells fill the
  view (computed, section 5).
- An upper limit for things that move across the screen: about 40 pixels per frame at 60
  frames per second, or the eye cannot follow them (Le Muzic and others).
- Added in review. Nothing but NAND sets pairs of view height, in wiring tracks, and gate delays
  per second: 1500 and 633,600 (real time), 900 and 2,600, 330 and 42, 34 and 9, 6.4 and 11, 1.2 and
  22. Between two pairs the logarithm of the speed is interpolated in the logarithm of the height
  (js/app.js, lines 84 to 89). A slider lets the user take over. Measured in the running page: 633,600
  down to a height of 1,473, then 1,922 at 722, 195 at 416, 24 at 131, 9 at 26 and 22 at 0.6.

Mine, a rule for our page:

- Our levels do not resemble each other, so one power will not do. Give each level an
  anchor: a view width w_i and a rate_i at which the thing to watch there (a game frame, an
  instruction, a gate delay) takes a comfortable time. Between anchors, interpolate
  ln(rate) linearly in ln(w):

```
rate(w) = rate_i (w / w_i)^p_i ,   p_i = ln(rate_{i+1} / rate_i) / ln(w_{i+1} / w_i)
```

  Life Universe is the case where all p_i are equal. Added in review: Nothing but NAND already uses
  exactly this form, so cite it. Its curve is steep at first (a factor of about 240 while the height falls
  from 1500 to 900) and nearly flat from single gates down.
- ARCHITECTURE.md section 9 asks for 1,048,576 cycles per second below z = 0.3 and one
  instruction in several seconds at gate level. Taking 0.2 cycles per second at z = 25 (my
  guess), the mean power is about 3.5, far steeper than 1 or 1.37. At rho = 1.42 and V = 0.9
  the rate then changes by a factor of about 90 in every second of flight, and only about 0.2 s
  of game time passes after the slowdown begins. The game will seem to freeze early in the descent.
  Try it on people. Starting the slowdown earlier would soften it.
- Drive the rate from the zoom on the screen now, not from the target of the flight.
- Show the current time scale on the screen.


## 4. Closest projects

Dates: the published pages were last changed on 8 October 2026 (NAND-16 by twelveand0), 16
November (From Switch to CPU), 17 November (Silicon), 30 November (Nandwich) and 7 December
2026 (Inside the Computer), according to their servers. I do not know when each first appeared.

### From Gate to Game (davisbuilds, October 2026)

https://github.com/davisbuilds/oneshots/tree/main/runs/gate-to-game (merged as
https://github.com/davisbuilds/oneshots/pull/11)

Read. Corrected in review: first known second-hand only. The reviewer then read the README, the
brief, the progress log and src/trace.js, app.js and machine.js in full, src/scene.js in part, and
ran the page from a local copy. No published copy was found. Its test suite was not run.

It does:

- One HTML file. A processor of 1,753 NAND gates, an assembler, a compiler for a small
  C-like language called Tin, and a brick-breaking game that plays itself until you take
  over.
- Zooms without a cut from one game pixel to one transistor, about 24 million times in nine
  steps: game, pixel, the instruction that drew it (source line, assembly, 16-bit word), the
  processor in that cycle, adder, gate, four-transistor NAND, cross-section.
- Click another pixel to follow that one. Every write to the screen is logged with its cycle
  and register state. The path is then traced back from the write through gates whose output
  changed, to the first one in the adder, or else to the deepest one.
- Time: past the pixel level "time stops", and the processor "resumes when you come back
  out" (README; confirmed in app.js and in the running page). A key replays the cycle one gate delay
  at a time.
- Transistors are switches, on or off. The arithmetic unit was expanded to 3,136 transistors
  and agrees with the gates. The cross-section is a schematic, not to scale.
- In the page only the processor runs as gates. Memory, screen and ROM are arrays.
- Tests check, for hundreds of pixels, that the traced cycle wrote that pixel and that the
  chosen gate changed.
- The program level also shows the chain of calls that led to the instruction, for example
  "called as fill() ← draw_walls() ← main()" (seen in the running page).
- Corrected in review: keys are mentioned, but only as controls for the player. The trace covers one
  clock cycle. A search of the code found no earlier instruction in the trace, no key press as a cause
  and no second run without a cause.

Added in review, from the running page: pixel (0, 8) was written in cycle 3,211 by the instruction
`M = D` at ROM word 208, from line 57 of the source; 189 gates changed in that cycle, 4 of the 9 in the
full adder on the path; the last level shows which transistor conducts.

Mine: closest to ours. It has the pixel-to-transistor descent and part of the "why" chain.
It shows a recorded cycle inside a stopped machine. Its schematics sit inside each other and
are not one physical chip, which is why its range is 24 million and ours about 330. It says
which gate changed, not whether the pixel depends on it.

### Nothing but NAND (Rektoooooo, December 2026). Added in review

https://github.com/Rektoooooo/nothing-but-nand (commit 274823c, 23 December 2026; first commit the
evening before), live at https://nand.sebthe.dev

Read: README; js/ride.js, why.js, twin.js, sim.js, machine.js, words.js, how.js and labels.js in full;
js/app.js, chipview.js and chip.js in part. The page was run from a local copy, down to the last level.
"Follow a signal" was watched as far as gate 13 of 60; the rest of it was read in the code. Its tests
were read in part and not run.

It does:

- A game console with Bricks or Snake. Processor, program, picture memory (32 x 32 pixels) and scratch
  memory are 12,989 NAND gates, 13,321 with Snake, at 7,200 clock cycles per second (README).
- One camera from the console through circuit board, chip, blocks and one gate to one transistor and an
  illustration of silicon atoms, while the game keeps running (README; seen).
- One chip. The page places every gate and routes 65,954 pieces of wire on two layers of metal while it
  loads, and what you zoom into is that layout (README). Each pixel is a latch on the chip, so the picture
  can be seen in the memory (seen).
- The program stands on the chip in assembly, one instruction beside each row, and the current row is lit
  (labels.js). It is written in assembly. There is no higher language.
- Speed follows zoom by a continuous rule (section 3).
- "Follow a signal": the simulator can record which change caused which. The page walks back from a pixel
  that has just lit up to the clock, and flies along the wires. The page picks the pixel. The path stays
  inside one clock cycle (ride.js). In the run that was watched, the page counted 60 gates.
- "Break a gate": any gate can be jammed on or off. A second chip without the fault runs beside it from
  the same moment, and the page reports how many gates and pixels go wrong and when the program takes a
  wrong turn (twin.js, why.js).
- A transistor is shown as conducting or not from the two inputs of its gate (app.js, function
  `conducts`). Transistors are not simulated on their own and not taken from the layout.
- Clock, reset, buttons, screen glass and speaker are ordinary code, and the page says so (README).

Mine: with From Gate to Game the closest work to ours, and the closest in looks: one chip with its picture
memory in view. What it does not have: a choice of pixel, a source language, a cause earlier than the
current clock cycle, a key press as a cause, and a test of the causes it shows. Its comparison of two chips
answers the opposite question, what a fault leads to, but the method is the one we need.

### NAND-16 (somethingbig.ai, 2026)

https://somethingbig.ai/computer. I found no author's name. It was discussed at
https://news.ycombinator.com/item?id=49871018 about 1 October 2026 (thread second-hand).

Read: the page, its main script and seven of its modules (clock, status display, help, tour,
bullet time, fault lab, small map), searched as text and read in the relevant places.

It does:

- A 16-bit computer of 277,248 NAND gates. Processor, memory, operating system and Tetris
  ("NANDTRIS") all run on the gates (page description).
- "zoom, continuously, from the desk down to a single NAND gate" (help).
- Pointing at a monitor pixel shows its value and the latch that stores it. A double click
  flies to that latch (fault lab module, help).
- The screen is a set of latches in video memory, read from the simulation once per frame.
  Programs are written in the machine's own assembly language, and the assembler also runs in
  the page (tour).
- Clock from 0.25 Hz to 32,768 Hz and unlimited, set by hand. In the modules I searched, only
  the keyboard and the clock panel change it. Zoom does not.
- How signals are drawn follows the clock, not the zoom: every gate delay up to about 1.4 Hz,
  every clock edge up to 15 Hz, one sample per frame above that (main script).
- "Bullet time" records one cycle and replays it gate delay by gate delay, shows the slowest
  path, and outlines gates that changed more than once.
- Gates can be stuck at 0 or 1. An audit runs sampled cycles again on a second, independent
  simulator and turns red on a mismatch (help).

Mine: like ours, each pixel has a physical home on the chip. The page says where a pixel is
stored, not why it has that value. It is down to gates, not transistors. I saw no compiler
for a higher language.

### Silicon (PauLopNun, 2026)

https://github.com/PauLopNun/silicon, live at https://paulopnun.github.io/silicon/

Read: README and the text shown by the live page, directly. Its design documents were not
read (section 9).

It does (README unless noted):

- An 8-bit computer of 2,603 NAND gates and 127 flip-flops, 256 opcodes, a C-like language
  with its own compiler, and a first-person maze game.
- A flight from the whole processor to one pin of one gate. Blocks open as you approach, with
  no level switches and no popping. The camera uses the path of van Wijk and Nuij.
- Two engines, tested equivalent cycle by cycle. The fast one runs the game at 45 frames per
  second. The gate engine reaches about 205 thousand cycles per second, 2 to 3 frames. Left
  on automatic, the gate engine takes over while you look at gates "and the program runs
  slower" (live page).
- At full speed, 256 cycles of every frame are also run on the gates, as a sample, to show
  which are busy (live page).
- Pause and play one cycle back in the order it settles. Stick a gate at 0 or 1 and watch the
  game break. A tour in nine steps. Links that open a place, such as
  `?at=cpu/alu/adder8/fa3`.
- Every position is a whole number plus a small rest, so that 32-bit floats suffice.
- The 64 KiB of memory are an array.

Mine: the best engineering model for our page. The slowdown is a cost of computing, not a
choice about what can be seen. No transistors and no trace from a pixel to its cause.

### From Switch to CPU (Orel Magidish, 2026)

https://switchtocpu.com, code at https://github.com/OrelMag/MOSFETtoRISCV

Read. Corrected in review: the README was first known second-hand only. The reviewer read about two
thirds of it directly (repository commit 7f7292b, 16 November 2026), the manual pages on "Why?", the code
behind "Why?" (src/sim/explain.ts, all but its last 40 lines) and the start of src/sim/ablate.ts. The texts
inside the live page's script were read in part by the first reader. Not run.

It does:

- A course of 94 chapters and 182 building tasks from the transistor to a RISC-V processor
  of 68,339 NAND gates that runs programs compiled from a subset of Python (README).
- "Every wire value is computed: a gate-level simulator in which every NAND takes one delay
  unit, and a switch-level solver for transistors" (live page).
- Option "Open blocks as you zoom": zoom into a block and its inside opens over it, live, down
  to transistors (live page).
- "Slow motion: one gate delay at a time" is a switch in the top bar (live page).
- A dual-core version was placed and routed on the open SkyWater 130 nm process (README).
- Added in review. "Why?" on any wire explains its value "step by step, back to the inputs that decide it"
  (manual, workbench page). At a NAND with output 1 it follows one input at 0 and names the others that
  would do as well; at output 0 it needs every input. It stops at stored values: "it holds the value it took
  at the last clock edge or write". Below the gate it says "decided by the transistor network inside"
  (explain.ts).
- Added in review. "Each part" removes every part of a block in turn, or holds it at 0 or 1, and lists which
  outputs go wrong over the whole truth table. It works for blocks without memory and with at most 12 input
  bits (ablate.ts).
- Added in review. The sandbox has a RISC-V computer with a 64 x 64 screen, and a Pong for a smaller 16-bit
  processor. Doom runs on an interpreter, not on the gates: "a frame would take about 13 minutes" (README).

Mine: the only one here with RISC-V, transistor simulation and a real layout. They are parts
of a course and not one zoom on one running game. Time is controlled by hand. Corrected in review: the
first version of this entry missed the "Why?" button. It is the best worked-out answer to "why does this
wire have this value" that we found, but only for the present moment, and it starts from a wire, not from
a pixel.

### NAND-16 (twelveand0, 2026)

https://twelveand0.github.io/nand16/

Read: the page's code in part, directly (speed control, tour, transistor panel, help texts).
README second-hand.

It does:

- 86,120 NAND gates: processor, memory, video memory and a 16-core graphics unit. Runs Snake
  and a tiny operating system. Zooms from the board to one gate.
- Speeds are chosen by hand: 4 kHz ("real time"), maximum, 40 Hz, 2 Hz, and gate by gate at 12
  delays per second.
- In the guided tour each stop sets the speed: 36 gate delays per second at the full adder, 20
  Hz at the graphics unit, back to real time on leaving.
- Clicking a gate draws its four transistors, conducting or not according to its inputs.
- Sound depends on how deep you are.

Mine: the tour ties speed to place, by hand and in steps. The transistors are drawn from the
gate's inputs, not simulated.

### Nandwich (VideoGameOutlaw)

https://videogameoutlaw.github.io/nandwich/

Read: live page text directly, README second-hand.

It does: an 8-bit computer of about 3,700 NAND gates. "Zoom from the CPU block diagram down to
individual gates while it runs" (page description). A view with one time unit per gate shows
when each change settles. A speed slider is set by hand.

Mine: smaller than the others, the same idea, no transistors.

### Inside the Computer (Ayan Sarkar)

https://ayan-1829.github.io/inside-the-computer/

Read: README directly. The page was not read.

It does: click-through levels from a desk down to a logic gate, with a working 8086 emulator.

Mine: levels are separate scenes, not one continuous zoom into a running machine.


## 5. Sources on time and zoom

### Life Universe (saharan, 2022)

https://oimo.io/works/life/. Article: "Life Universe: A Technical Explanation", 10 April 2023,
https://blog.oimo.io/2023/04/10/life-universe-en/

Read: article in full. The page's script, searched, with the time step and the speed slider
read there. Two discussions second-hand
(https://news.ycombinator.com/item?id=39799755 and
https://news.ycombinator.com/item?id=33978978).

It does:

- An endless Game of Life made of itself. Each cell is a pattern of 2,048 by 2,048 smaller
  cells, and each of those is again such a pattern. One step of a big cell takes 35,328 steps
  of the small ones (article, "Structure and number of states").
- You can zoom in and out without end, and what you see stays consistent. Only what is needed
  is computed, and unknown outer levels are chosen when you first need them (article).
- In every update of the page, time advances by this many small steps:

```
a * 50 * 35328 ^ ( ln(W) / ln(2048) )
```

  W is the larger of the half width and half height of the view, measured in big cells, and a is the
  multiplier of a speed slider, shown as "x1" and so on (function `step` in main.js).
- The page moves to the next level up when a small cell would be narrower than two pixels, and down when
  the cells of the level below would be wider than two pixels. Position, view size and time are rescaled
  together (functions `Sc`, `Qg` and `Pg` in main.js).
- The article does not explain this rule. In the discussion one reader says the speed changes
  smoothly with zoom, and another wishes for an indicator of how much game time passes per
  second.

Mine, computed from the code and not measured: at "x1" and 60 updates per second, a view two cells wide
shows one step in about 12 seconds, and a view 200 cells wide about 47 steps per second. Because time is
rescaled by 35,328 whenever size is rescaled by 2,048, the speed does not jump when the level changes.

Mine: this is the precedent for "time zooms with space". The slider multiplies the zoom rule
instead of replacing it, so both work together. We should cite it.

### terra (miran248, 2026)

https://github.com/miran248/terra, design in https://github.com/miran248/terra/issues/39
(opened and closed on 4 October 2026)

Read: README and issue, second-hand. Code not read.

It does: a small procedural planet with physics, day and night. README: "World time slows
smoothly from full speed nearby to half speed at whole-planet scale". The issue gives the
multiplier m = 1 - 0.5 (3 z^2 - 2 z^3), z from 0 (nearest) to 1 (farthest). It uses the zoom
actually reached, not the one asked for. The base rate and the multiplier are kept apart, so that
the multiplier is never applied twice, and pause does not depend on either.

Mine: continuous, but the opposite direction and a factor of two only. Keeping pause, base rate and
zoom multiplier apart is worth copying.

### Hanson, Fu, Wernert 2003

Andrew J. Hanson, Chi-Wing Fu, Eric A. Wernert, "Visualizing Cosmological Time", in Data
Visualization: The State of the Art, Kluwer 2003, pp. 423-438,
https://doi.org/10.1007/978-1-4615-1177-9_29

Read: the abstract and the first two pages only (the publisher's free preview). I found no open
copy of the rest.

It does: concludes that "a basic strategy for time scaling should ordinarily track the scaling
of space". When the space scale is changed interactively, time is scaled in a similar way. Extra
time controls let the user choose among motions of different speed at one space scale. Objects
may have different depictions for different time steps, like level of detail in space (abstract).

Mine: the clearest statement of the idea that I found. The paper of 2000 below already has it in one
clause. I cannot say how much of the 2003 work was built.

### Hanson, Fu, Wernert 2000

Andrew J. Hanson, Chi-Wing Fu, Eric A. Wernert, "Very Large Scale Visualization Methods for
Astrophysical Data", Data Visualization 2000 (Eurographics and IEEE TCVG symposium), pp. 115-124.
https://homes.luddy.indiana.edu/hansona/papers/vissym00.pdf

Read: full text, 11 pages.

It does: navigation across the whole range of astronomical scales. The conclusions list, among
the methods used, "scaling both spatial navigation control and time-scale of simulations to the
scale of the current local data representation", with more on time scaling as future work. Data
are kept near unit scale, with a power of ten as a fourth coordinate. Objects have different
depictions at different scales.

Mine: shows that the idea was in use in 2000, but gives no formula for time.

### Fu and Hanson 2007

Chi-Wing Fu and Andrew J. Hanson, "A Transparently Scalable Visualization Architecture for
Exploring the Universe", IEEE Transactions on Visualization and Computer Graphics 13(1), 2007,
pp. 108-121. https://homes.luddy.indiana.edu/hansona/papers/cwfu-2007-powersof10.pdf

Read: all sections, not the last appendices or the references.

It does: scaling in space only. The conclusion names extreme ranges in time as something still to
be explored.

### Igarashi and Hinckley 2000

Takeo Igarashi and Ken Hinckley, "Speed-dependent Automatic Zooming for Browsing Large
Documents", UIST 2000, pp. 139-148.
https://www-ui.is.s.u-tokyo.ac.jp/~takeo/papers/uist2000.pdf

Read: full text, 10 pages. Equation (2) was checked on the rendered page.

It does:

- The view zooms out when you scroll fast, so that the picture moves over the screen at a
  constant speed: (1) scale = constant / speed.
- Setting scale directly from (1) made it drop suddenly. Making scale exponential in the hand
  movement gave an even change: scale = s0^((dy - d0) / (d1 - d0)), equation (2) and Figure 4.
- Zooming back in needs a limit on its speed, or the picture swells when the user stops or turns
  round. Zooming out needs none (Figure 5).
- Seven test users. Browsing: six of seven preferred it, with about equal times. Map: four of
  seven, mixed times.
- It worked where landmarks remain in the small view, such as headings or a coastline. The authors
  do not recommend it for collections of images, and found it confusing for sound.

Mine: the same law as rate proportional to view width, with the user's own motion in place of
simulated time. The lesson about equal ratios per second also applies to a time scale. A patent
covers the scrolling method: US 6,747,680, "Speed-dependent automatic zooming interface",
Igarashi, Horvitz, Hinckley (abstract read).

### Le Muzic and others 2015

Mathieu Le Muzic, Manuela Waldner, Julius Parulek, Ivan Viola, "Illustrative Timelapse: A
Technique for Illustrative Visualization of Particle-Based Simulations", IEEE Pacific
Visualization Symposium 2015, pp. 247-254.
https://www.cg.tuwien.ac.at/research/publications/2015/lemuzic_2015_timelapse/lemuzic_2015_timelapse-paper.pdf

Read: full text, as reprinted in Le Muzic's PhD thesis "From Atoms to Cells: Interactive and
Illustrative Visualization of Digitally Reproduced Lifeforms", TU Wien 2016.
https://www.cg.tuwien.ac.at/research/publications/2016/LeMuzic_2016_PhD/LeMuzic_2016_PhD-PhD-Thesis.pdf

It does:

- "Temporal zooming" is a control of its own (section 4.1): a factor z >= 1 sets how many
  simulation steps go into one frame.
- Fast motion is smoothed so that single molecules can still be followed, in the whole picture, in
  a region, or by depth (section 4.2).
- Limit: the eye follows smoothly up to about 50 to 70 degrees per second, so things should move
  less than about 40 pixels per frame at 60 Hz, 110 pixels per inch and 60 cm (section 4.2).
- 26 users: smoothing made molecules easier to follow.

Mine: not tied to spatial zoom. The 40 pixel limit gives us a number for signals on wires. I
recomputed it: 2,400 pixels per second is 50 degrees per second at that distance.

### Miao and others 2019

Haichao Miao, Tobias Klein, David Kouřil, Peter Mindek, Karsten Schatz, M. Eduard Gröller,
Barbora Kozlíková, Tobias Isenberg, Ivan Viola, "Multiscale Molecular Visualization", Journal of
Molecular Biology 431(6), 2019, pp. 1049-1070, https://doi.org/10.1016/j.jmb.2018.09.004
https://www.cg.tuwien.ac.at/research/publications/2019/Miao_2019/Miao_2019-Paper.pdf

Read: in part (abstract, the passages on time, conclusion). 22 pages.

It does: a survey. The section "Bridging temporal scales" reports one method, Illustrative
Timelapse. The conclusion says that long, large and complex data have so far been handled one at a
time, and asks how many scales of space and time can be shown together.

Mine: a survey of this field published in 2019 did not report time tied to spatial zoom.

### Pálenik and others 2019

Juraj Pálenik, Jan Byška, Stefan Bruckner, Helwig Hauser, "Scale-Space Splatting: Reforming
Spacetime for Cross-Scale Exploration of Integral Measures in Molecular Dynamics",
arXiv:1907.09939v1.

Read: in part (abstract, introduction, start of related work, passages found by search). 11 pages.

It does: lets the analyst explore scales in space and in time at once, in linked views. Scale here
means how strongly the data are smoothed, not the speed of playback.

### Patents on joint zooming of map and timeline

US 7,499,046 and US 7,609,257, William Wright and Thomas Kapler, Oculus Info.

Read: abstracts and the passages on zooming.

It does: "simultaneous spatial and temporal zooming". The user selects events, and both the map and
the shown stretch of time are fitted to them.

Mine: this ties the shown range of time to the shown area, not the speed of a simulation.


## 6. Zooming interfaces

### Perlin and Fox 1993 (Pad)

Ken Perlin and David Fox, "Pad: An Alternative Approach to the Computer Interface", SIGGRAPH 93,
pp. 57-64. https://www.cs.umd.edu/projects/hcil/jazz/learn/papers/siggraph-93-origpad.pdf

Read: full text, 11-page copy.

It does: defines semantic zooming, where an object changes what it shows with its size, for example a
title, then a summary, then the text (1.3). Each place has an address (x, y, z), z the base 2
logarithm of scale (3.1). Each object has a range of visibility and a range in which it fades (3.2).
It is always told its magnification before it draws (3.5). Parts of a calendar are made when needed
and then thrown away (section 2).

### Bederson and Hollan 1994 (Pad++)

Benjamin B. Bederson and James D. Hollan, "Pad++: A Zooming Graphical Interface for Exploring
Alternate Interface Physics", UIST 94, pp. 17-26.
https://www.cs.umd.edu/projects/hcil/jazz/learn/papers/uist-94-pad.pdf

Read: all body text, 10 pages.

It does: two ways to zoom semantically. Different objects at different sizes (-minsize, -maxsize), or,
preferred, one object whose program draws it according to its size. A trip longer than one screen zooms
out to the midpoint, then in. The zoom rate stays constant when the frame rate changes. 600,000
objects at about 10 frames per second.

### Furnas and Bederson 1995

George W. Furnas and Benjamin B. Bederson, "Space-Scale Diagrams: Understanding Multiscale
Interfaces", CHI 95, pp. 234-241.
https://www.cs.umd.edu/projects/hcil/jazz/learn/papers/chi-95-spacescale.pdf

Read: full text, 8 pages.

It does: draws all scales at once, each point becoming a ray (u = xz, v = z). Ranges of semantic zoom
become bands in this picture (Figure 11). For separations under one to three window widths, a plain pan
is best. The truly shortest path is left open. Van Wijk and Nuij solved it in 2003 with their measure.

Mine: one such picture of all our levels, with their fade ranges, would show gaps and overlaps.

### Victor 2011

Bret Victor, "Up and Down the Ladder of Abstraction", October 2011,
https://worrydream.com/LadderOfAbstraction/

Read: all text. The interactive figures were not run.

It does: a step up means showing a system for all values of a variable at once, not a zoom in space. The
reader first controls time with a slider. Pointing at a place in the abstract picture steps down to that
concrete case. The insight comes in the steps between levels, not at any one level.

Mine: supports "point at a place, go down to the concrete state", which is our click on a pixel. It has
no hardware example.

### Solen, Oddo, Munzner

Mara Solen, Matt Oddo, Tamara Munzner, "A Design Space for Multiscale Visualization",
arXiv:2404.01485v2, 16 July 2025.

Read: in part (abstract, introduction, section 4.2.3).

It does: sorts 52 examples of multiscale pictures. Its one dimension on time, "visceral time", is about
the time a viewer feels passing while travelling, not simulated time.

### Immidisetty and Turakhia 2026

Satya Kamala Immidisetty and Dishita Turakhia, "Reasoning Across Scales: Learning Challenges and
Opportunities for Immersive Technologies in Chip Design Education", arXiv:2611.01361v1, 31 October 2026, 23 pages.

Read: in part, through section 5.2.4.

It does: five interviews and a study of course plans. Moving across scales is harder than zooming, because
what is shown changes meaning (4.2.2). Animations need accurate timing and must say which parts are
simulated and which are schematic (4.2.4). Zooming into a model "is not, by itself, an explanation"
(5.2.1). They propose activities. They did not build them.

Mine: a warning for us. Keep the same net highlighted through each change of picture, and say on the page
what is simulated.


## 7. Maps of code

### Wettel and Lanza 2007 (CodeCity)

Richard Wettel and Michele Lanza, "Visualizing Software Systems as Cities", VISSOFT 2007.
https://www.si.usi.ch/assets/publications/conf/vissoft/vissoft2007/WettelL07.pdf

Read: full text, 8 pages.

It does: classes are buildings, packages are districts. Height stands for the number of methods, base
size for the number of attributes. The inside of a class is left out on purpose (2.1). There are only five
heights, because the full range of sizes is more than one can grasp at once (2.2).

Mine: little bearing on our zoom. The five sizes are a useful trick for text and wires far away.

### Bragdon and others 2010 (Code Bubbles)

Andrew Bragdon, Robert Zeleznik, Steven P. Reiss, Suman Karumuri, William Cheung, Joshua Kaplan,
Christopher Coleman, Ferdi Adeputra, Joseph J. LaViola Jr., "Code Bubbles: A Working Set-based Interface
for Code Understanding and Maintenance", CHI 2010.
https://www.eecs.ucf.edu/~jjl/pubs/p2503-bragdon.pdf

Read: in part (abstract, start of the introduction, the section on extending the screen).

It does: small editable pieces of code on a wide canvas. One key switches between normal size and a 50
percent overview. Free scaling of pieces was rejected, because programmers found it hard to read code in
different and small sizes.

Mine: do not make people read source at odd sizes. Snap to a readable size when the camera rests.

### DeLine and others 2012 (Debugger Canvas), and Code Canvas

Robert DeLine, Andrew Bragdon, Kael Rowan, Jens Jacobsen, Steven P. Reiss, "Debugger Canvas: Industrial
Experience with the Code Bubbles Paradigm", ICSE 2012.
https://microsoft.com/en-us/research/wp-content/uploads/2016/02/p1064-213-deline.pdf

Read: in part (introduction, parts of the design rationale, related work, conclusions).

It does: opens each method in its own bubble as the program runs, with arrows for calls. It says that Code
Canvas shows all definitions of a project like a map and uses semantic zoom. Some users
valued the canvas and others did not. It helped most with long call paths and with large or unfamiliar
code, and works best as a mode of the normal tool, not a replacement.

Mine: this is my only source on Code Canvas. The paper on it was not available (section 9).


## 8. Views of hardware

### Visual 6502 (from 2010) and Visual ARM1 (2015)

http://www.visual6502.org/ and its simulator, http://visual6502.org/JSSim/index.html. On the ARM1: Chris
Williams, "Meet ARM1, grandfather of today's mobe, tablet CPUs: watch it crunch code live in a browser", The
Register, 28 November 2015 (title has a dash where I put the colon),
https://www.theregister.com/software/2015/11/28/meet-arm1-grandfather-of-todays-mobe-tablet-cpus-watch-it-crunch-code-live-in-a-browser/783737

Read: the front page, the text of the simulator page, and the article, directly. The simulators were not run.

It does: a transistor-level simulation of the 6502, built from about 20,000 polygons traced from
photographs of the chip, coloured by logic state, in the browser. Keys zoom and step. The project says the
model can run Atari games, and that joined to a model of the Atari 2600 video chip it has produced frames of
video from them (front page). The ARM1 was built from its original layout file, about 25,000 transistors, with
zoom and single steps.

Mine: the reference for a real layout simulated live. The texts I read mention one
picture at all sizes, and no program source, gates or screen on the browser page. Time is in the
viewer's hands, by single steps or running.

### ChipExplorer3D (EPFL)

Embedded Systems Laboratory, EPFL, https://www.epfl.ch/labs/esl/chipexplorer3d/

Read: that page, directly. The viewer was not run.

It does: shows a chip layout file in 3D in one HTML file, built up layer by layer, with a human hair for
scale. Nothing runs on the chip.

### "Zoom into a Computer Chip" (NISE Network)

https://www.nisenet.org/sites/default/files/ZoomComputerChip_Poster_May10.pdf

Read: the text of the poster, directly.

It does: printed steps from a laptop to a transistor gate, with sizes.


## 9. Not read or blocked

- Rest of Hanson, Fu, Wernert 2003 (closed). It is the most important gap for the question about time.
- van Wijk and Nuij, "A model for smooth viewing and navigation of large 2D information spaces", IEEE
  Transactions on Visualization and Computer Graphics 10(4), 2004, pp. 447-458. No open copy found. A
  catalogue entry says that it covers automatic zooming, rotation and unequal scaling.
- DeLine and Rowan, "Code canvas: zooming towards better development environments", ICSE 2010. No open copy
  found.
- Pad++ in the Journal of Visual Languages and Computing 7, 1996. Downloaded, not read.
- US 8,561,015, "Source code semantic zoom and spatial layout". The page was not served. US 8,966,398,
  which the search returned beside the two map and timeline patents, was not read.
- Silicon beyond its README and live page. The session tool that attaches a repository was refused by the
  permission check, and I did not try to get the files another way. Its design documents may say more about
  its camera and its engines.
- terra: only second-hand. Its code was not read. From Gate to Game was read directly and run in review.
- The space simulators Celestia, SpaceEngine and Universe Sandbox were not checked for time tied to zoom.
- Not searched: video games in general, films, patents beyond those above, work in other languages than
  English.


## 10. Reading status

Papers and articles: 11 read in full, 9 in part, 3 patents in part, 5 known but not read.

- In full: van Wijk and Nuij 2003, Reach and North 2018, Igarashi and Hinckley 2000, Hanson and others 2000,
  Le Muzic and others 2015, Perlin and Fox 1993, Bederson and Hollan 1994, Furnas and Bederson 1995, Wettel
  and Lanza 2007, Victor 2011, saharan 2023.
- In part: Hanson and others 2003, Fu and Hanson 2007, Miao and others 2019, Pálenik and others 2019, Solen
  and others, Immidisetty and Turakhia 2026, Bragdon and others 2010, DeLine and others 2012, and Chi-Wing Fu,
  Wooi-Boon Goh, Junxiang Allen Ng, "Multi-touch techniques for Exploring Large-Scale 3D Astrophysical
  Simulations", CHI 2010, https://www.cse.cuhk.edu.hk/~cwfu/papers/multitouch_nav/paper/multitouch_nav.pdf
  (abstract and a word search, which found no control of time).
- Projects: eight computers one can look into, one of them added in review; Life Universe through its
  article and code; terra second-hand only. Two were run in review: From Gate to Game and Nothing but NAND.


## 11. Search log

In order, as typed. "Extended" marks the slower, deeper search mode. Queries 3, 19, 20, 21 and 24 look for
something that already does the whole project.

1. van Wijk Nuij "Smooth and efficient zooming and panning" 2003 InfoVis pdf
2. interactive visualization that slows down time as you zoom in, coupling spatial scale with temporal scale
3. interactive web page zoom from running game down to CPU, logic gates and transistors live simulation in browser (partial matches only: ARM1, Visual 6502, EPFL)
4. Hanson Fu Wernert "Visualizing Cosmological Time" pdf time scaling space scaling animation
5. Perlin Fox "Pad: An Alternative Approach to the Computer Interface" SIGGRAPH 1993 pdf semantic zooming
6. Bederson Hollan "Pad++: A Zooming Graphical Interface for Exploring Alternate Interface Physics" UIST 1994 pdf
7. Furnas Bederson "Space-Scale Diagrams: Understanding Multiscale Interfaces" CHI 1995 pdf
8. "time scale" changes automatically with zoom level molecular to cellular multiscale visualization "temporal" "spatial zoom" illustrative timelapse (no automatic coupling)
9. space-time zoom: simulation speed tied to zoom level, camera scale determines time rate, powers of ten interactive universe atoms game
10. Chi-Wing Fu Andrew Hanson "A Transparently Scalable Visualization Architecture for Exploring the Universe" spatial and temporal scale pdf
11. "Cosmic Clock" Hanson Fu SIGGRAPH Video Review 2000 time scale slows space scale powers of ten light travel
12. "Visualizing Cosmological Time" Hanson Fu Wernert "we scale time" OR "time-scale controls" OR "spacetime" interactive navigation full text (no open full text)
13. Miao Klein Kouřil et al. "Multiscale Molecular Visualization" 2019 Journal of Molecular Biology "cross scales on time and space" survey pdf
14. zoomable processor chip visualization semantic zoom from architecture block diagram to gates to transistors layout interactive tool paper (no such paper; patents and arXiv 2611.01361)
15. Bret Victor "Up and Down the Ladder of Abstraction" 2011 interactive essay
16. DeLine Rowan "Code canvas: zooming towards better development environments" ICSE 2010 pdf semantic zoom (no open copy)
17. Bragdon "Code Bubbles" working set-based interface CHI 2010 pdf; Wettel Lanza "Visualizing Software Systems as Cities" VISSOFT 2007 pdf (Bragdon only)
18. Wettel Lanza "Visualizing Software Systems as Cities" 2007 CodeCity pdf
19. (extended) see inside a computer explorable explanation: play a game then zoom through program, machine code, CPU, logic gates, transistors, all simulated from scratch (found Silicon, Inside the Computer)
20. (extended) Tetris running on a transistor-level simulated CPU in the browser, zoom into the chip layout and watch gates switch live, from scratch compiler and RISC-V (found From Switch to CPU)
21. (extended) Show HN zoomable CPU in browser every NAND gate simulated fly into the processor while a game runs on it (found From Gate to Game, both NAND-16, Nandwich)
22. (extended) simulation time slows down automatically as user zooms in to smaller scale, "time scale" linked to zoom level, interactive exhibit cells molecules atoms (nothing relevant)
23. NAND-16 somethingbig.ai computer built from 277,248 NAND gates NANDTRIS zoom how it was made author (found the discussion thread, no author)
24. (extended) "powers of ten" computer explorable zoom from screen pixel to transistor continuous zoom web "every level" live simulated CPU (nothing relevant)
25. van Wijk Nuij "A model for smooth viewing and navigation of large 2D information spaces" IEEE TVCG 2004 pdf (no open copy)
26. Chi-Wing Fu PhD dissertation Indiana University "space and time" scaling visualization astrophysical "power scaled coordinates" time scale interactive thesis pdf (not found)
27. (extended) simulation time rate automatically linked to camera distance or zoom level, space simulator "time" slows down when closer speeds up when zoomed out, option auto time scale zoom (found terra)
28. (extended) multiscale visualization coupled spatial and temporal scale navigation "temporal level of detail" zoom changes simulation speed molecular machinery cell paper "scale of time" "scale of space" interactive (nothing new)
29. (extended) game mechanic zooming out speeds up time, zooming in slows down time, simulation speed tied to zoom level continuous scale cell to galaxy interactive (found Life Universe)
30. (extended) "zoom" controls "time scale" interactive explorable explanation "the further you zoom in the slower" time OR "slows down as you zoom in" simulation (Life Universe again)
31. "Life Universe" saharan oimo recursive Game of Life time scale zoom paper OR article infinitely zoomable simulation speed changes with zoom similar projects computer CPU (nothing similar for a processor)
