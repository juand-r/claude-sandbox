# Prior work: asking a machine "why"

Written 23 December 2026. One of several search clusters for the glass computer project.

## What this file covers

The project is a web page that shows one complete simulated computer running a small
falling-blocks game. You can pause it, click a pixel and ask why it is lit. The page then traces
the cause back through the store instruction, the source line, the gates and the transistors to the
key press, and it checks each claimed cause by running the machine again without it.

This file records what already exists for that one feature: tools that let a person ask why, tools
that trace a value back in time, tools that confirm a cause by running again, and work on what the
word "cause" should mean.

Each entry has four parts.

- The reference line says who, when, what and where.
- "Read" says exactly what I read and how.
- "It does" holds facts from the source, with their place in it.
- "Mine" holds my own inference about our project. It is not in the source.

"Not found" always means: not found in the 38 searches listed at the end. That is weaker than
saying that a thing is new.

A reviewer checked this file on the same day with 46 further searches and found that three of its answers
were wrong or too strong. They are marked "Corrected in review". The new entries are 31 to 37 (group H).

## Short answers

### 1. Does any system trace one cause through pixel, source, instruction, gate and transistor?

Corrected in review: yes, one does, for a single clock cycle. From Gate to Game (entry 31) starts from
any pixel you click and shows the source line, the instruction, the gate and the transistor of the write
that drew it. It does not go back to earlier instructions. This file first said that no system joins all
five. What remains not found is a trace that joins all five over several instructions.

The other systems join two or three of the five levels.

- Pernosco goes from a pixel to the memory value, the source line and the processor instruction,
  back in time, and stops there (entry 8).
- The Whyline goes from a painted stroke to the source line, and it records key presses and mouse
  clicks as events that can stand in an answer (entries 1 and 2).
- The C64 Debugger goes from a pixel of an emulated home computer to the memory cell and to the
  instruction that stored it. That is one step, not a chain (entry 6).
- ChiselTrace, a patent by Novas and the why command of JasperGold go backwards through circuit
  signals, clock cycle by clock cycle (entries 26, 22 and 28).
- IRSIM goes backwards through the nodes of a transistor circuit (entry 30).
- Cadence Indago and Synopsys Verdi show software and circuit side by side. The Indago slides claim
  a cause search over all parts of a simulation, but the only crossing they show is from test bench
  to circuit (entries 24 and 25). I could not read the user manuals of these products, so they may
  do more than I say here.

Mine: the levels are covered by two separate groups of tools, one for programs and one for circuits.
Corrected in review: I wrote here that no trace takes the step from "this instruction wrote this value"
to "these gates worked it out". From Gate to Game takes it, for the instruction that wrote the pixel (entry
31). RootCanal takes it the other way, from a gate and a clock cycle to the instruction (entry 37).

### 2. Does any system confirm each step by running again without the claimed cause?

For programs yes, under conditions that our machine does not need. For circuits only on request, or
for chosen suspects. Corrected in review: for a chain that starts at a pixel, only with a change that the
user makes by hand (Afterimage, entry 32). A system that tests every step of such a chain by itself was
not found.

- Cleve and Zeller 2005 test every link of a cause-effect chain by changing the state of the program
  and letting it run on. They need one failing and one passing run, and they work on the variables of
  C programs (entry 13).
- AID 2020 forces events back to their good value and runs again. It looks for a path in which each
  element is a cause of all later ones. It needs many passing and failing runs of a program that fails
  only sometimes (entry 15).
- Zhang and others 2007 run a program again with one branch flipped, to see whether the branch
  mattered for a value (entry 14).
- The Novas patent lets the user change one signal value and simulates the affected part of the
  circuit again (entry 22). RTLDetective forces signal values in a simulator to test suspects
  (entry 27).
- Beer and others 2009 mark causes on a circuit waveform with a counterfactual test, but they edit
  the recorded trace and do not simulate the circuit again (entry 20).
- Added in review: Afterimage lets the user edit a register, a memory cell or an input at a past moment and
  runs the same machine code again beside the original run (entry 32). Nothing but NAND runs a healthy chip
  beside a broken one (entry 33). From Switch to CPU removes every part of a small block in turn and lists
  which outputs go wrong (entry 34).
- The Whyline papers and the Pernosco pages that I read describe no such check. The Whyline papers of
  2008 and 2010 say that delta debugging could be added to make the answers more precise (entry 2).

### 3. Does anything already do the whole project?

Not found. Queries 4, 23, 29 and 37 described the whole project in four different wordings, and
queries 18 and 34 described tracing across software and hardware. They returned circuit simulators,
emulators and teaching pages. None of the pages that I opened has a why question. I did not open
every result. Corrected in review: one result that I did not open, From Gate to Game (query 29), does the
zoom and the first part of the trace (entry 31). The whole project is still not found. Teaching sites that show many layers belong to another search cluster
(`full-stack-teaching.md` in this folder, which I have not read).

### Reading status in counts

| Kind of source | Read in full | Read in part | Not read |
|---|---|---|---|
| Papers | 12 | 12 | Korel and Laski 1988; Halpern and Pearl's own papers; the 2020 article on rr and Pernosco; the CHI '95 paper on ZStep |
| Patents | 2 (description, not the claims) | 3 | |
| Web pages, manuals, slides | Pernosco (11 pages), Verdi product page, Indago slides, RenderDoc (2 pages), ZStep 94, go6sim, Merlin | C64 Debugger manual, IRSIM manual and tutorial, PIX, REVEN | user manuals of Verdi, SimVision, Questa and JasperGold |

No tool was run by the first reader, and entries 1 to 30 come from documents. The review added one paper read
in part and six programs, of which two were run (entries 31 and 33).

## The systems side by side

"Yes" means that the source I read says so. "Not seen" means that what I read does not mention it.

| System (entry) | Starts from a pixel | Source line | Instruction | Circuit signal or gate | Transistor | Confirms by running again |
|---|---|---|---|---|---|---|
| Pernosco (8) | yes, for some Linux windows | yes | yes | no | no | not seen |
| Whyline (1, 2) | yes, from drawn objects | yes | bytecode, inside the tool | no | no | no, suggested as an addition |
| C64 Debugger (6) | yes | symbols can be loaded | yes | no | no | not seen |
| Scry (4) | from a page element | yes | no | no | no | no |
| NuzzleBug (3) | from a sprite | program blocks | no | no | no | not seen |
| Cleve and Zeller (13) | no | yes | no | no | no | yes, every link |
| AID (15) | no | events in the program | no | no | no | yes |
| Novas patent (22) | no | circuit source | no | yes | no | on request, one change at a time |
| ChiselTrace (26) | no | circuit source | no | yes | no | no |
| RTLDetective (27) | no | circuit source | no | yes | no | for suspects |
| Indago slides (25) | not seen | program and circuit | shown beside the rest | yes | not seen | not seen |
| IRSIM `path` (30) | no | no | no | circuit nodes | yes | not seen |
| From Gate to Game (31), added in review | yes, any pixel | yes | yes | yes | yes | no |
| Afterimage (32), added in review | yes, any pixel | assembly | yes | no | no | yes, for a change the user makes |
| Nothing but NAND (33), added in review | yes, but the page picks it | no | printed beside its row on the chip | yes | shown, not in the trace | a broken chip against a healthy one |
| From Switch to CPU (34), added in review | no, from a wire | no | no | yes | names the gate, stops there | parts of small blocks, removed in turn |

What the table shows, corrected in review: one row, From Gate to Game, is filled from the pixel to the
transistor, but only for one clock cycle and without a second run. One system that runs again starts from a
pixel, Afterimage, but the user makes the change and the trace ends at the instruction. No row has both.

## Entries

### A. Asking a program why it did something

#### 1. Whyline, 2004

Andrew J. Ko (now Amy J. Ko) and Brad A. Myers, 2004, "Designing the Whyline: A Debugging Interface
for Asking Questions about Program Behavior", CHI 2004, Vienna, pages 151 to 158.
https://hci.rwth-aachen.de/materials/conferences/CHI2004/1p151.pdf

Read: full text, all eight pages.

It does:
- Lets a programmer pick a "why did" or "why didn't" question about what the program just did. The
  prototype works in Alice, a teaching environment for 3D programs (p. 151 to 153).
- Gives three kinds of answer: the assumption in the question is false, the action always or never
  happens, or a chain of data and control flow (p. 152).
- Shows the answer as a timeline. Some arrows stand for conditions and say true or false, others
  carry values. The user can drag a time cursor through the run, and a double click on an action asks
  what caused it (p. 154).
- Records assignments and uses of values and slices the latest run. At first it shows at most two
  conditions, and more on demand (p. 155).
- Uses a Pac-Man game both as its worked example (p. 153) and as the study task (p. 155).
- Reports that when the authors watched programmers earlier, 68% of the questions were "why didn't"
  questions and 85% were about a single object (p. 153).
- Tests with four people without and five people with the tool (p. 155). The tool was useful for 19 of
  24 questions, and in six matched situations the time fell by an average factor of 7.8 (p. 156).
- Gives one case where the answer ended at a key: a participant asked why Pac moved right and saw that
  the direction had been set because "down was pressed". She needed 28 seconds; the matched case
  without the tool took 182 seconds (Table 3, p. 156).
- Reports that users wanted to look inside the built-in actions and could not (p. 157).
- Contrasts itself with Zeller's method, which needs a failing and a passing run (p. 158).

Mine: this is the direct ancestor of our question, down to the arcade game and the key press at the end
of the chain. The answers are read from a recorded trace and are not tested. The wall that its users
met, a built-in action that cannot be opened, is the wall that our page removes, since every action of
our machine opens into instructions and gates. The 68% also suggests that "why is this pixel dark" may be
asked as often as "why is it lit", although the figure comes from programmers who looked for errors and not
from visitors to a page.

#### 2. Whyline for Java, 2008, and its later versions

Amy J. Ko and Brad A. Myers, 2008, "Debugging Reinvented: Asking and Answering Why and Why Not Questions
about Program Behavior", ICSE '08, Leipzig, pages 301 to 310.
https://faculty.washington.edu/ajko/papers/Ko2008JavaWhyline.pdf

Read: full text, all ten pages. The later versions only in part:
- Ko and Myers, "Finding Causes of Program Output with the Java Whyline", CHI 2009, Boston: abstract and
  passages found by keyword.
- Ko and Myers, "Extracting and Answering Why and Why Not Questions about Java Program Output", ACM
  Transactions on Software Engineering and Methodology 20(2), Article 4, August 2010, 36 pages: Sections
  5, 6.3, 6.5 and 7.4 and passages found by keyword.
- Myers and Ko, US 7,735,066 B1, "Debugging interface", Carnegie Mellon University, filed 7 October 2005,
  published 8 June 2010: keyword search only.

It does (2008 paper):
- Lets the user click a painted stroke and ask why its colour is what it is. The answer is a chain of
  events, each with its source line, call stack and local values (p. 302).
- Records a trace by changing the bytecode as classes are loaded, and analyses the trace after the
  program has stopped. The trace is enough to reproduce a run but not necessarily to execute it again
  (p. 303).
- Builds a history of input and output that ties pixels to the data and logic that painted them.
  Mouse and key events are recorded; input and output done in native code is not (p. 303).
- Answers "why did" with a dynamic slice, shown as a tree of causes that opens on demand (p. 305), and
  "why didn't" by looking for the reason that a line was not reached or that a value was not the
  expected one (p. 305 to 306).
- Folds away code that the user is unlikely to know (p. 306). A command called "go to source" jumps over
  argument passing to the place where a value was made (p. 307).
- Costs a slowdown of 1.7 to 15.3 times. The largest trace has 35,193,667 events in 283.6 MB
  (Table 1, p. 307).
- In a pilot with one task, nine Whyline users needed a median of 4 minutes. A group of 18 expert
  programmers from an earlier study, without the tool, had needed 10 (p. 308).
- Says that runs of more than a few minutes are not practical, that "why didn't" answers are possible
  explanations and not final ones, and that delta debugging could be added for more precise answers
  (p. 309).

It does (later versions):
- CHI 2009, abstract: Whyline users succeeded about three times as often and about twice as fast.
- 2010, Section 3.4: every question depends on tying the pixels to the program logic behind them.
- 2010, Section 6.5: the answers reason only about causes, can be large because they are slices, and can
  lead to dead ends when the user does not see that a listed event matters.
- Patent text: the idea may be built with special hardware or as part of an emulator or simulator.

Mine: the trace here is a recording, so the tool can say what influenced a value but cannot show that the
value depends on it. Our machine can be run again exactly, so we can. The patent text shows that asking
why inside an emulator was foreseen in 2005, so that idea alone is not new. What I did not find is the
chain below the instruction and the test of each link.

#### 3. NuzzleBug, 2024

Adina Deiner and Gordon Fraser, 2024, "NuzzleBug: Debugging Block-Based Programs in Scratch", ICSE 2024,
Lisbon. DOI 10.1145/3597503.3623331, https://arxiv.org/abs/2309.14465

Read: full text, all 13 pages.

It does:
- Adds stepping backwards, a time slider and questions of the form "why did", "why didn't" and "when did"
  to Scratch, a programming language for children (Sections 3 and 4).
- Answers with one sentence in a speech bubble and a graph of program blocks below it. The graph keeps
  cause and time apart, which the authors name as a simplification of the Whyline (Section 4.2).
- Draws an edge dashed and crossed out in red where a condition did not have the needed value, or where
  the flow stopped (Section 4.2).
- Study with 11 teachers and 125 pupils (Section 5). The share of repaired programs was higher on six of
  eight tasks, with a significant difference only for Task 6. Time was higher on all tasks, significantly
  for Tasks 1, 4 and 6.

Mine: this is the best source on how to word an answer for people who are not engineers, which is our
audience. It is also a warning: on seven of eight tasks the gain was not significant, and every task took
longer. I take it as a reason to give the short answer first and the rest on demand.

#### 4. Scry, 2015

Brian Burg, Amy J. Ko (printed as Andrew J. Ko) and Michael D. Ernst, 2015, "Explaining Visual Changes in
Web Interfaces", UIST '15, Charlotte. DOI 10.1145/2807442.2807473,
https://homes.cs.washington.edu/~mernst/pubs/dom-tracing-uist2015.pdf

Read: full text, all 11 pages.

It does:
- Follows a chosen element of a web page and saves its picture, page structure and styles each time that
  it changes visibly. The user picks two of these states and compares them.
- A click on a difference shows the operations that produced it, each with a JavaScript stack trace. One
  of the examples is a Tetris clone (Figures 5 and 6).
- States that it does not explain causes in the way the Whyline does (footnote 3).
- Names as future work an "uninterrupted causal chain" from user input through JavaScript to the layout,
  going back to past states, and deleting single style properties whose removal does not change the
  picture (Future Work).

Mine: the wish list in its last section is close to our feature, moved to web pages: the whole chain from
input to picture, back in time, with a removal test. I did not find a later paper that carries it out, but
I did not search for one either.

#### 5. ZStep 94, 1995

Christopher Fry and Henry Lieberman, 1995, "Programming as Driving: Unsafe at Any Speed?", CHI '95
demonstrations. https://chi1995.chistatic.hosting.acm.org/proceedings/demos/cf_bdy.htm

Read: the page in full. The paper "Bridging the Gulf Between Code and Behavior in Programming" (CHI '95) is
only cited there; I did not find its text and have not read it.

It does: describes a debugger that can run a program backwards, with one click from a graphical object to
the code that drew it, and one click from an expression to its value and its graphical output.

Mine: clicking on a picture to find the code that drew it is at least thirty years old. We should not
present that step as an idea of ours.

#### 6. C64 Debugger, 2016 to 2017 (later called Retro Debugger)

Marcin Skoczylas (SLAJEREK of SAMAR), "C64 Debugger", manual for version 0.64.56, 35 pages.
https://files.commodore.software/reference-material/manuals/commodore-64-manuals/software-manuals/c64-debugger-manual-v0.64.56.pdf

Read: Sections 3.2, 3.3, 3.7, 4.2 to 4.4 and the change log entry for version 0.60. The rest was only searched. The
program was not run.

It does:
- Shows the working state of an emulated Commodore 64, with the memory as a table of numbers (Section 3.2)
  and as a map (Section 3.3).
- A click with the control key on a memory cell, in either view, scrolls the program listing to the
  instruction that stored the value there (Sections 3.2, 3.3).
- The picture view records the state of the video chip for every cycle of a frame. Moving the mouse over
  the picture leads to the code that was running when the beam drew that spot or, in other modes, to the
  code that saved the pixel in memory. The memory view moves to the matching address (Section 3.7,
  Table 4). The picture view came with version 0.60 on 23 June 2017 (change log).
- Can load symbol files that tie addresses to lines of assembler source (Section 4.4).

Mine: this is the closest thing I found to "click a pixel of a whole emulated computer and get the store
instruction". It gives one step and stops. It also makes a distinction that we need: "which code was running
when this spot was drawn on the screen" is a different question from "which code put this pixel in memory".

#### 7. Pixel history in graphics debuggers

RenderDoc, "Tip #17 - Pixel history view", https://renderdoc.org/tips/17, and "How do I inspect a pixel value?",
https://renderdoc.org/docs/how/how_inspect_pixel.html. Microsoft PIX, "GPU Captures",
https://devblogs.microsoft.com/pix/gpu-captures/

Read: the two RenderDoc pages in full. On the PIX page only the passage on pixel history.

It does: for a chosen pixel, lists every drawing event of the frame that changed it or tried to, coloured by
whether it had an effect (RenderDoc tip). From an entry the user can go on to debug the shader for that pixel
(RenderDoc, PIX).

Mine: showing the failed attempts next to the write that won is useful. In our game the same pixel is written
many times, and "these three stores were overwritten later" is part of a good answer.

### B. Recording a run and going back in time

#### 8. Pernosco

Robert O'Callahan and Kyle Huey, Pernosco, documentation on https://pernos.co/about/. Undated pages, read on 23
December 2026.

Read: 11 pages in full: the home page and the pages on overview, dataflow, screenshots, instructions, vision,
related work, control flow, JavaScript, callees and additional views. The one paper about it that I found, O'Callahan,
Huey, O'Dell and Coatta, "To catch a failure: the record-and-replay approach to debugging", Communications of the
ACM 63(8), August 2020, DOI 10.1145/3386277, was refused by the server (error 403) and is not read.

It does:
- Shows the contents of the application windows over time and lets the user zoom in to single pixels.
  "Clicking on a pixel explains the dataflow leading to that pixel." It works for programs that use the X11
  window system and draw with simple bitmap copies (Screenshots page).
- A click on any value shows where it came from, back in time. Plain copies are shown and then followed further
  without being asked. Heuristics highlight the copies that matter. Data is followed through pipes and sockets
  between programs (Dataflow page).
- Shows the stream of processor instructions of a thread with the registers and memory they changed. A click on a
  register value starts the same trace (Instructions page).
- For JavaScript in the V8 engine it shows source and native instructions together (JavaScript page).
- Records with rr, then replays with binary instrumentation and builds a database of the processor-level state
  that can be searched (Vision page).
- Names the comparison of a run where something happened with a closely related run where it did not as a possible
  future feature (Vision page, "Comparing executions").
- Credits Bil Lewis with the term "omniscient debugging" and lists earlier systems (Related work page).

Mine: of everything I read, this comes nearest to our feature, and it does it for real programs on real
processors. It covers the upper half of our chain: pixel, value, source line, instruction. Its floor is the
instruction. We go on into the gates, and we test each link. We should cite it first. Its habit of walking through
plain copies without being asked is worth taking over.

#### 9. rr

Robert O'Callahan, Chris Jones, Nathan Froyd, Kyle Huey, Albert Noll and Nimrod Partush, 2017, "Engineering
Record And Replay For Deployability: Extended Technical Report", https://arxiv.org/abs/1705.05937

Read: in part: abstract, the start of the introduction, and the passages on checkpoints and reverse execution
found by keyword.

It does: records and replays Linux programs with low overhead, without changes to the kernel or special hardware
(abstract). Running backwards is simulated by making and resuming checkpoints, and making one typically takes less
than ten milliseconds (Section 6.1).

Mine: rr has to work hard because real machines are not repeatable. Ours is repeatable by construction. A log of
key presses with their clock cycle and a snapshot now and then is enough to return to any moment.

#### 10. Omniscient Debugger, 2003

Bil Lewis, 2003, "Debugging Backwards in Time", AADEBUG 2003, Ghent, pages 225 to 235,
https://arxiv.org/abs/cs/0310016

Read: full text, all 11 pages.

It does:
- Records every state change and every method call of a Java program. Afterwards the user can select any variable
  and go back to where it was set (Section 1).
- Lets the user call a method with changed values in a second timeline that does not touch the recording
  (Section 2.6, p. 229).
- Observes that a wrong value on the output gives the user a handle, and one can walk back from it step by step,
  while missing output gives no direct handle (Section 3.1, p. 230).
- Holds about 10 million events (Section 3.2). Slows typical programs down between 7 and 300 times (Section 4).
- Several small studies with 2 to 8 people: all found the source of the bug within fifteen minutes (Section 3.3).

Mine: the second timeline is the right picture for our check. The changed run is a branch beside the original,
which stays as it was.

#### 11. Timelapse and Dolos, 2013

Brian Burg, Richard Bailey, Amy J. Ko (printed as Andrew J. Ko) and Michael D. Ernst, 2013, "Interactive
Record/Replay for Web Application Debugging", UIST 2013, St Andrews.
https://homes.cs.washington.edu/~mernst/pubs/record-replay-uist2013.pdf

Read: in part, about 87% of the text. The end of the related work and the conclusion are unread.

It does:
- Records keyboard, mouse, timers, network, random numbers and time in the WebKit browser engine and replays them
  exactly (section on the record and replay infrastructure).
- Its worked example is a bug in a Space Invaders game. The developer replays one key press at a time until a
  second bullet appears, then goes back by one, and so knows which key press led to it (debugging scenario, Figure 1).
  The person does this by hand; the tool does not work it out.
- Compares the number of page nodes and of dispatched events between the two runs to notice when a replay drifts
  away from the recording, and warns the user (Implementation).
- Slowdown is below 1.1 times for interactive work and at most 1.65 times otherwise (Overhead, Table 2).
- Study with 14 developers, two of them for the pilot: they were not significantly faster or more successful, and
  the tool distracted the less skilled ones (abstract, Study Design, Results).

Mine: the cheap drift check by counting is useful for us. After we remove a cause, the changed run may no longer be
in step with the original, and we have to know that before we compare one pixel. The study result is a second
warning that being able to go back in time is not in itself an explanation.

### C. Confirming a cause by running again

#### 12. Cause-effect chains, 2002

Andreas Zeller, 2002, "Isolating Cause-Effect Chains from Computer Programs", FSE-10, Charleston, pages 1 to 10.
https://www.st.cs.uni-saarland.de/papers/fse2002/p201-zeller.pdf

Read: full text, all ten pages.

It does:
- Defines the cause of an event as an earlier event without which the effect "would not have occurred" (Section 2).
- Takes a failing and a passing run, stops both at the same place, copies parts of the state from one to the other
  with a debugger and lets the program run on. Each test ends in fail, pass or unresolved. The set of differences
  shrinks until every one that is left matters. Done at several moments, this gives a chain (Section 3).
- Example with the GCC compiler: 871 differences in the state came down to one variable in 44 tests (Section 3.3).
- Always needs a second, passing run, and finds one cause where there may be several (Section 5).
- Contrasts the method with slicing: a slice holds what could have had an influence, a cause-effect chain holds what
  the test runs have shown, at the price of the runs (Section 6.1).

Mine: the last point is the reason for our check. A trace gives candidates; a run without the candidate gives
evidence. We do not need a passing run as a donor of good values, but then we must say what value we put in place of
the removed one (see idea 1 below).

#### 13. Cause transitions, 2005

Holger Cleve and Andreas Zeller, 2005, "Locating Causes of Program Failures", ICSE '05, St. Louis, pages 342 to 351.
https://www.st.cs.uni-saarland.de/papers/icse2005/p88-cleve.pdf

Read: full text, all ten pages, appendix included.

It does:
- Looks for the moments where one variable stops being the cause of the failure and another begins. It finds them by
  a search in time that halves the interval, with a state comparison at each step (Section 4).
- Requires that every reported cause causes all later causes as well as the failure. When a new cause is put between
  two old ones, the earlier one has to be tested again against it (footnote 2, p. 346, and appendix).
- Needed about 12 hours for the GCC example, which the authors put down to slow access to the state through a
  debugger. States cannot be compared where the two runs have taken different paths (Section 6, p. 346 to 347).
- On the Siemens test programs, 35.66% of the runs place the defect within the first 10% of the code, against 16.51%
  for the best earlier method. This holds when the programmer skips places that cannot matter. The defect itself is
  hit in 5.43% of the runs (Section 7, p. 349).
- Sums up that the user learns why and where the program failed, "with each causality proven by a set of
  experiments", and proposes a search from coarse to fine as future work (Section 8, p. 350).

Mine: this is the closest precedent for our promise that every step is confirmed by running again. Three things are
different. It explains a failure against a run that passed; we explain one pixel in one run. It works on the
variables of a C program and does not go down to instructions or gates. And its cost of hours comes from the
debugger; our simulator holds its whole state in its own memory. The rule in footnote 2 should be ours too: test
each cause against every later one, not only against its neighbour.

#### 14. Execution omission errors, 2007

Xiangyu Zhang, Sriraman Tallam, Neelam Gupta and Rajiv Gupta, 2007, "Towards Locating Execution Omission Errors",
PLDI '07, San Diego. https://www.cs.purdue.edu/homes/xyzhang/fall07/Papers/pldi07.pdf

Read: full text, all ten pages.

It does:
- Shows that an ordinary dynamic slice misses a cause that acts because some code did not run (Section 1).
- Finds such hidden dependences by running the program again on the same input with one branch forced the other way,
  and looking at whether the value in question changes (Section 3.1). One check costs one run (Section 3.2).
- Lines up the two runs so that it can find the matching point in the changed one (Algorithm 1, p. 5).
- Stops a run that does not end with a timer, and then reports no dependence (Section 3.1, p. 4).
- Needed between 1 and 313 such checks per bug (Table 3).
- Says itself that the method can miss a dependence when it flips only one branch at a time (Section 5, p. 9).

Mine: three lessons. A trace of values that were written cannot explain a pixel that stayed lit because an erase was
skipped. The changed run needs a rule for "the same moment". And a run that hangs is not evidence that the cause did
not matter, so we should show it as a separate outcome and not count it as "no".

#### 15. AID, 2020

Anna Fariha, Suman Nath and Alexandra Meliou, 2020, "Causality-Guided Adaptive Interventional Debugging",
SIGMOD '20, Portland. DOI 10.1145/3318464.3389694,
https://people.cs.umass.edu/~ameli/projects/causality/papers/aid.pdf

Read: in part, Sections 1 to 6.1, about 60%. I know the evaluation only from the abstract and the introduction.

It does:
- Works on programs that fail only sometimes. From the logs of many good and bad runs it builds a graph of possible
  causes by order in time (Section 4).
- Runs the program again while forcing a chosen event to the value that it has in good runs, and keeps only the links
  that this confirms (Sections 3.2 and 5).
- The path that it looks for is defined so that every element is a counterfactual cause of every later element
  (Definition 5.1).
- Tests groups of events together and halves them. The worked example needs 8 interventions where one by one would
  need 11 (Section 5.2).
- Assumes a single root cause (Section 5.1). It does not support causes of the form "either of two", because neither
  one alone makes a difference (Section 3.1).
- Intervenes only where the developer has said that it is safe (Section 3.2).

Mine: together with entry 13 this is the clearest case of confirming every step by running again. The case that it
leaves out, either of two, is an everyday case for us: an OR gate with two ones at its inputs.

#### 16. Causal Testing, 2020

Brittany Johnson, Yuriy Brun and Alexandra Meliou, 2020, "Causal Testing: Understanding Defects' Root Causes",
ICSE '20, Seoul. DOI 10.1145/3377811.3380377, https://people.cs.umass.edu/~brun/pubs/pubs/Johnson20icse.pdf

Read: in part, Sections 1 to 4.2, about 35%.

It does: an extension of the Eclipse editor called Holmes changes the input of a failing test a little, runs it again,
and shows the user the most similar inputs that pass and that fail, with their traces. In an experiment with 37
developers they named the cause 86% of the time with the tool and 80% without (abstract, Section 1).

Mine: it changes only what goes into the program and nothing inside the run. For us this is the last link: "with this
key press, without it, with it one frame later" is a display that people will understand at once.

### D. Dynamic slicing

#### 17. Agrawal and Horgan, 1990

Hiralal Agrawal and Joseph R. Horgan, 1990, "Dynamic Program Slicing", PLDI 1990, pages 246 to 256.
https://www.cs.purdue.edu/homes/xyzhang/fall07/Papers/p246-agrawal.pdf

Read: full text, all 11 pages, from a scan with recognised text. I did not look at the figures as pictures.

It does:
- Separates the static slice, all statements that might affect a value, from the dynamic slice, those that did affect it
  for this input. In the first example statements 1, 2, 3, 5, 6 and 8 shrink to 1, 2 and 3 (Section 3).
- Shows that marking statements is not accurate enough, because one statement can run many times with different sources.
  The accurate version makes one node for each time a statement runs (Section 3.3).
- This graph grows without limit as the program runs. A reduced graph merges nodes that depend on the same things
  (Section 3.4).
- Says that the slices of Korel and Laski can be larger than needed (Section 4).

Mine: the same gate and the same instruction act millions of times in our machine, so a node must be "this gate in this
clock cycle". We can avoid the growth: we do not have to store the graph, because we can run the machine again from a
snapshot and work out the part that the user opens.

#### 18. Korel and Laski, 1988

Bogdan Korel and Janusz Laski, 1988, "Dynamic program slicing", Information Processing Letters 29(3), pages 155 to 163,
October 1988. DOI 10.1016/0020-0190(88)90054-3

Read: not read. I checked the record at Crossref. The text is behind a paywall and I found no free copy.

It does: I cannot say from my own reading. Entry 17 says that their slices are made with extended data-flow equations and
may include statements that are not needed.

Mine: cite it as the origin of the term only if someone reads it first.

### E. What counts as a cause

#### 19. Halpern, 2015

Joseph Y. Halpern, 2015, "A Modification of the Halpern-Pearl Definition of Causality", https://arxiv.org/abs/1505.00162

Read: in part, Sections 1 and 2 and Section 3 up to Example 3.5, about 60%. The original papers by Halpern and Pearl are
not read.

It does:
- Starts from the simple test: A is a cause of B if B would not have happened without A. It shows where this fails: Suzy
  and Billy both throw a stone at a bottle, Suzy's hits first, and without her throw the bottle would still have broken
  (Section 1).
- Gives a definition where, while testing A, other things may be held fixed, but only at the values they really had
  (Section 2.3). What passes the simple test is a cause under all versions of the definition (Proposition 2.2).
- Either of two enough: a match and a lightning strike each suffice to burn the forest. The pair together is the cause and
  each one is "part of a cause" (Example 3.1).
- One comes first: add "whose stone hit" to the model, hold "Billy's stone did not hit" fixed as it really was, and then
  removing Suzy's throw saves the bottle (Example 3.2).

Mine: this is the theory for the cases where our check gives a surprising answer. If two stores write the same colour, or an
OR gate has two ones, removing one of them changes nothing, although both are plainly part of the story. The paper gives
exact words and an exact procedure for both cases (ideas 2 and 3 below).

#### 20. Beer and others, 2009

Ilan Beer, Shoham Ben-David, Hana Chockler, Avigail Orni and Richard Trefler, 2009, "Explaining Counterexamples Using
Causality", CAV 2009, LNCS 5643, pages 94 to 108.
https://link.springer.com/content/pdf/10.1007/978-3-642-02658-4_11.pdf

Read: full text, all 15 pages. The journal version (Formal Methods in System Design 40(1), 2012) is not read.

It does:
- Takes a recorded waveform on which a rule about a circuit fails and marks pairs of signal and clock cycle with red dots. A
  marked value is one whose switch would, under some change of other values, change the verdict (Section 1, Figure 1,
  Definitions 3 and 4 on p. 99).
- Is part of IBM's verification tool RuleBase PE, for every such waveform (abstract, p. 103).
- Gives a case where three signals are all wrong in the same cycle: no single switch changes the verdict, and yet each of the
  three is a cause (Example 3, p. 99 to 100).
- The exact problem is NP-complete, so the tool computes a superset in linear time (p. 97, p. 99, p. 102). On waveforms of 1000
  cycles two of the three reported formulas took less than 2 seconds and the third took 70 seconds (p. 104 to 105).
- Works on the recorded values and the rule alone. It does not simulate the circuit with the switched value.

Mine: the only place where I saw the Halpern and Pearl idea built into a hardware product. It shows that the display can be very
simple: a dot on each value that matters. It answers "which values make this rule fail", not "which gates made this value".

#### 21. Datta and others, 2015

Anupam Datta, Deepak Garg, Dilsun Kaynar, Divya Sharma and Arunesh Sinha, 2015, "Program Actions as Actual Causes: A Building
Block for Accountability". https://www.mpi-sws.org/~dg/papers/csf15-cause.pdf

Read: in part, Sections I, II and III.A to III.C, about 30%.

It does: finds which program steps in a log caused a breach of security. First it looks for a minimal start of the log that is
enough to produce the breach. Then it drops the steps that only let a program move on, which it calls "progress enablers". It
separates causes that act together from causes that act independently (Sections I and III).

Mine: in our machine every pixel depends on the clock, on every instruction fetch and on the reset. All of these pass the removal
test and none of them is an answer. We need the same split into "keeps the machine going" and "carries the reason".

### F. Hardware: tracing a signal back in time

#### 22. IC behavior analysis system, 2006 (Novas, now Synopsys)

Yu-Chin Hsu, Furshing Tsai, Yirng-An Chen, Kunming Ho, Tayung Liu, Chieh Changfan and Wells Woei-Tzy Jong, US 7,079,997 B1, "IC
behavior analysis system", Novas Software, priority 9 April 2001, filed 10 May 2002, published 18 July 2006. Assigned to SpringSoft
in 2008 and to Synopsys in 2013. https://patents.google.com/patent/US7079997B1/en

Read: the whole description. The claims are not read.

It does:
- FAN-IN: shows the evaluation of the circuit statement that set a value, with the values of its inputs. Inputs that influenced the
  result are highlighted and the others are not. In the example an accumulator takes the value C because LD is 1, and its own old value
  is not highlighted (Figure 8). Repeating the command goes back in time (Figures 9 and 10).
- FAN-OUT: the same in the other direction (Figure 14).
- EVALUATE: the user changes a value and sees which later values change (Figure 11). The tool builds a small circuit from only the
  affected part and simulates only that, and only for the stretch of time on display, which is faster than simulating everything.
- JUSTIFY: the user types the value that was expected. The tool tries every possible value of each independent input, one input at a
  time, and lists the single changes that would give it (Figure 12).
- ECO: the user edits a circuit statement and sees the effect (Figure 13).
- Works out which write set an element of a memory array, even when the array is not in the recorded data (Figure 18).
- Changed values go into a copy; the recording of the original run stays as it was.

Mine: this is the closest hardware precedent, because it puts tracing back and running again with a change in one display. It stays
inside the circuit: no program, no screen, no transistors. The user asks for each re-run by hand, and the tool does not confirm each link
of a trace on its own. That the ideas live on in the Verdi product is my guess from the owners and the wording. This is not a legal
opinion on the patent.

#### 23. Active trace, 2003 (SpringSoft, now Synopsys)

Ming-Chih Lai, Chia-Huei Lee, Bang-Hwa Ho and Jien-Shen Tsai, US 6,546,526 B2, "Active trace debugging for hardware description
languages", Springsoft Inc, filed 19 January 2001, published 8 April 2003. https://patents.google.com/patent/US6546526B2/en

Read: abstract and the whole description. The claims are not read closely.

It does: the user picks a circuit element and a time, and the tool shows the one line of circuit source that was responsible for the
state of that element at that time. It finds the line by checking the conditions around each candidate against the recorded values.

Mine: this is the basic step, "who really drove this signal just now", in its simplest form. In our case the simulator knows the answer
directly.

#### 24. Verdi, Synopsys

Synopsys, Verdi product page, https://www.synopsys.com/verification/debug/verdi.html, undated, read on 23 December 2026.

Read: the product page in full. User guides are not read: one copy shows only a description, another was refused (error 403).

It does (product page): offers automatic tracing of signals over many clock cycles and temporal flow views, and as an option a
synchronised view of hardware and software in several windows, with embedded processor, circuit source, C and assembly.

Second-hand, from the description of a user's quick reference on Scribd: the temporal flow view traces values and unknown values
through clock cycles, based either on cycles or on transitions.

Mine: the pieces for a trace from a C variable into the circuit are in this product side by side. I found no public text which says that
one trace crosses from one to the other, and none which says that it does not.

#### 25. Indago, Cadence, 2015

Cadence, "Indago Debug Platform Overview", September 2015, 28 slides.
https://dvcon-proceedings.org/wp-content/uploads/Indago%E2%84%A2-Debug-Platform-Overview.pdf

Read: the text of all slides. I looked at slides 8, 10 and 23 as pictures.

It does:
- A click on any variable goes to the cause of its change, and the search can cross from one language to another (slide 6).
- Claims cause analysis "across all aspects of the simulation", drawing on databases for embedded software, test bench, circuit source and
  waveforms (slide 8).
- Shows a list and a tree of possible causes, crossing from test bench to circuit. It keeps the whole tree of decisions, and the user can go
  back to an earlier point (slide 10).
- Has a separate view for embedded software with C source, disassembly and waveform, with steps forwards and backwards (slide 23). The
  software data comes from trace files of ARM processors (slide 25).

Mine: on paper this is the nearest thing to one cause search through software and hardware. The slides show no example that goes from a C
variable into processor signals. They mention no re-run without the cause. These are sales slides, so both the claim and the gap should be
read with care.

#### 26. ChiselTrace, 2025

Jarl Brand, Casper Cromjongh, H. Peter Hofstee and Zaid Al-Ars, 2025, "ChiselTrace: Typed Behavioral Debugging in Chisel Through Signal
Dependency Tracing", IEEE NorCAS 2025. DOI 10.1109/NorCAS66540.2025.11231292,
https://repository.tudelft.nl/file/File_047636d8-4faa-4404-9ecc-cbb1c0c00258, code at https://github.com/jarlb/chiseltrace

Read: full text of the paper, nine pages with cover pages. Of the longer master's thesis by Brand (TU Delft, August 2025,
https://repository.tudelft.nl/file/File_deabc292-49e1-4499-8fa6-e718f7944901) only the abstract and passages found by keyword.

It does:
- Rebuilds from a recorded waveform which statements of the circuit source acted in each clock cycle, and links them in a graph of
  dependences. The viewer is built with web technology and puts the nodes into columns by clock cycle, with the values on the links
  (Sections IV and V).
- Supports one global clock only (Section IV).
- Example: a processor in which XOR was made to act as OR. The trace leads to the faulty line. It took 19 inspected statements instead of 27
  by hand, and reduced 298 lines to 62 (Section VI).
- Adds 8.2 seconds, or 50%, to compiling and simulating (Section VI).
- States that automatic tracing of drivers already exists in Synopsys Verdi, Cadence Xcelium and Siemens Questa (Section III).

Mine: the layout is a good model for the circuit part of our trace: one column per clock cycle, values written on the links. It begins at a
hardware signal and ends in the hardware source. It has no link to the program that the processor runs, none to gates or transistors, and no
re-run.

#### 27. RTLDetective, 2026

Neusha Javidnia, Ruisi Zhang and Farinaz Koushanfar, 2026, "RTLDetective: Agentic RTL Debugging through Dataflow Analysis and
Simulation-Guided Fault Localization", https://arxiv.org/abs/2611.31709

Read: full text, all seven pages.

It does:
- Goes backwards from a failing output through a graph of signal dependences (Section II.B, II.C).
- A language model predicts what the signals should have been. The test is run again with these values forced into the simulator for chosen
  clock cycles. The guess is accepted if the failing check now passes and no earlier check fails (Section II.C).
- Each suspected origin is then simulated once more with only its own value forced, and counts as confirmed if that alone repairs the check
  (Section II.C, Algorithm 1).
- Repairs 86.1% of 194 buggy versions of 15 small designs, 13.9 points more than the best other method. Of the 194 errors, 113 are
  errors of syntax (abstract, evaluation).

Mine: the last test is our check, one level up from gates: force one value, run again, see whether the effect goes away. The tool applies it to
suspects for a bug, not to every link of an explanation. The good value comes from a guess by a language model; we need none.

#### 28. FVDebug, 2025, and the why command of JasperGold

Yunsheng Bai, Ghaith Bany Hamad, Chia-Tung Ho, Syed Suhaib and Haoxing Ren (NVIDIA), 2025, "FVDebug: An LLM-Driven Debugging Assistant for
Automated Root Cause Analysis of Formal Verification Failures", https://arxiv.org/abs/2510.15906

Read: in part: abstract, start of the introduction, the sections on the causal graph, implementation details, and passages found by keyword. The
manual of JasperGold is not public and not read, so what I say about that tool is second-hand.

It does: calls a command of Cadence JasperGold, `visualize -why`, again and again to ask which signals caused a given value in a given cycle, back
over 20 cycles by default. Nodes are a signal, a cycle and a value. Where two paths meet, the double nodes are merged, so that the tree becomes a
graph. Language models then search the graph for the error.

Mine: so "why does this signal have this value in this cycle" is a stock command in a commercial tool. The merging step matters for us too: in a
processor many paths come back to the same few signals, and a tree would show them again and again.

#### 29. Automatically deriving dependencies, 2009

Frederick C. Furtek, US 7,516,109 B2, "Automatically deriving logical, arithmetic and timing dependencies", filed 2 November 2005, published 7
April 2009. https://patents.google.com/patent/US7516109B2/en

Read: in part, the summary and the first part of the description.

It does: describes a simulator that works from rules about signals and that can answer the question "Why does Signal S have Value V at Time T?" by
returning the rule and the input values that were used.

Mine: the same question as ours in nearly the same words, for a small circuit model, one step at a time. No processor, program or picture appears in
the part that I read.

#### 30. IRSIM, the `path` command

IRSIM, a switch-level simulator for MOS transistor circuits. Manual page, copy of 14 pages, undated,
https://www.ece.ucdavis.edu/~bbaas/116/docs/irsim_man.pdf. Tutorial, https://www.ece.ucdavis.edu/~bbaas/116/docs/irsim_tut.pdf

Read: the header, the command list and the entry for `path` in the manual, and the example in the tutorial. The rest was only searched.

It does:
- Simulates each transistor as a switch, or as a resistor with a switch (manual, Description).
- `path` followed by a node prints the chain of changes that led to the last change of that node. Each line gives the node, its new value, the time
  and the delay. The chain ends at a node that "was an input". The example has ten steps from the clock to a signal called Hit_v1 (manual, entry for
  `path`).
- A later copy of the manual page (on mankier.com) says that changes to the network can be simulated incrementally with the command `isim`.

Mine: this is the only backward cause trace at transistor level that I found. It is one chain of text made for finding slow paths: it names the last
input to arrive and not all inputs that were needed. Its four columns (node, new value, time, delay) are the right content for the last step of our
trace.

### G. Smaller items

- Ophir Friedler, Wisam Kadry, Arkadiy Morgenshtein, Amir Nahir and Vitali Sokhin (IBM), 2014, "Effective Post-Silicon Failure Localization Using
  Dynamic Program Slicing", DATE 2014, https://past.date-conference.com/date17/files/proceedings/2014/pdffiles/11.4_3.pdf. Read: abstract and the
  start of the introduction. It does: when a test program fails on a real chip, it slices the program on an instruction simulator to find the
  instruction that the chip got wrong. Mine: slicing a program to learn about hardware, but the trace does not enter the circuit.
- Mazzawi and Mouallem (Optima Design Automation), US 10,025,895 B2, "Circuit simulation using a recording of a reference execution", 17 July 2018,
  https://patents.google.com/patent/US10025895B2/en. Read: the first page, as an image, from the copy of the US patent office. It does: simulates a new run of a circuit with the help of recorded node values of a reference run. Mine: this is
  the trick that would make our checks cheap (idea 8).
- Tom Horak, Norine Coenen, Niklas Metzger, Christopher Hahn, Tamara Flemisch and others, "Visual Analysis of Hyperproperties for Understanding Model
  Checking Results" (the tool is called HyperVis), https://finkbeiner.groups.cispa.de/_assets/paper.BgXZ-6Kq.pdf, undated copy. Read: abstract. It does: shows
  a counterexample about several runs of a system in linked views, uses a causal analysis to highlight the values that contributed to the violation, and lets the
  user change the system and check it again. Mine: the same idea as entry 20 with a richer display. No program or picture is involved as far as the abstract says.
- go6sim, https://carledwards.github.io/go6sim/. Read: the page. It does: a machine with a 6502 processor in the browser, where the processor can run on
  a transistor netlist from the Visual 6502 data; written and read memory is tinted. No why feature is mentioned. Mine: a program on a
  transistor-level processor in a browser exists already.
- Merlin, https://carledwards.github.io/lets-go-merlin/. Read: the page. It does: runs the original program of a 1978 handheld game on an emulated
  TMS1100. It is not at gate level.
- REVEN 2.11 (Tetrane), documentation. Read: only by keyword. It does: has views for the history of a memory cell and for following data backwards
  through a recorded run. I found no link from a pixel to these views.

### H. Added in review, 23 December 2026

#### 31. From Gate to Game, 2026

davisbuilds, October 2026, https://github.com/davisbuilds/oneshots/tree/main/runs/gate-to-game

Read: README, src/trace.js, app.js and machine.js in full, and the page run from a local copy. The full entry is
in `zoom-interfaces.md`, section 4.

It does, for the question "why":
- Click any pixel. The page finds the clock cycle that last wrote it and shows the source line, the assembly, the
  machine word and the chain of calls.
- It rebuilds all wires of that cycle from the logged registers, compares them with the cycle before, and walks back
  from the output of the processor through gates that changed. It stops at the first gate in a full adder, or else
  at the deepest one. The author calls this "a rule of mine, chosen because it tells the clearest story", since 200
  to 450 gates change in a cycle (trace.js, README).
- It then shows which transistor of that gate switched.

Mine: this does the first link of our chain through all five levels. It says which gate changed, not whether the pixel
depends on it. It never leaves the cycle of the write. Its openness about choosing one gate out of many is a model for us.

#### 32. Afterimage, 2026

Mert Kanıbir, https://github.com/mertkanibir/afterimage (commit 7bda42e, 12 December 2026)

Read: README, docs/pixel.md, docs/history.md, docs/portfolio.md and crates/engine/src/session/view.rs in full. Not run.

It does:
- A debugger that runs backwards, for programs on a simulated RISC-V processor with a 160 x 100 screen, in the browser
  or on the command line (README).
- The button "Why is this pixel magenta?" goes to the exact execution of the store that wrote the pixel, one of 16,000
  runs of the same instruction. From there the reader follows six events back, through a table lookup, to the
  instruction that put the wrong number into a register (README; docs/pixel.md).
- The user changes a register, a memory cell or an input at a past moment and presses "Fork & fix". The same machine
  code runs again, the original run is kept, and the two pictures are compared: 247 of 16,000 pixels differ. "Different
  result" and "Changed output" are shown apart (README).
- Its limits: "A dependency identifies a contributing value. A preceding branch provides context." (README)

Mine: the closest to the upper half of our "why" feature, on the same kind of processor. It has assembly but no higher
language, no gates and no layout. The user has to guess which change to try; nothing tests each step. None of its
examples that I read ends at a key press.

#### 33. Nothing but NAND, 2026

Rektoooooo, December 2026, https://github.com/Rektoooooo/nothing-but-nand . The full entry is in `zoom-interfaces.md`,
section 4.

It does, for the question "why": "Follow a signal" walks back from a pixel that has just lit up, through every gate
change that caused the next, to the clock (js/ride.js). "Break a gate" compares a chip with a fault and one without it,
beat by beat (js/twin.js). A test in the repository checks that each gate on the path is wired to the one before it.

Mine: the path is a real chain of events, but it always ends at the clock edge of the same cycle. That is a true answer to
"what set this off" and an empty one to "why this pixel and not another".

#### 34. From Switch to CPU, the "Why?" button, 2026

Orel Magidish, https://github.com/OrelMag/MOSFETtoRISCV (commit 7f7292b, 16 November 2026). The full entry is in
`zoom-interfaces.md`, section 4.

Read: src/sim/explain.ts except its last 40 lines, the first 70 lines of src/sim/ablate.ts, and the manual pages on "Why?".

It does:
- Explains the present value of a wire by a tree of causes. A NAND with output 1 needs one input at 0, and the others at
  0 are named as doing as well. A NAND with output 0 needs all inputs (explain.ts).
- Folds the gates inside a block into one step, and unfolds them when the block is opened (explain.ts).
- Stops at anything stored, with the words "it holds the value it took at the last clock edge or write" (explain.ts).
- Removes each part of a small block in turn and compares the whole truth table (ablate.ts).

Mine: at one moment in time this is the same rule as the one we need for a gate. Where it stops, at stored values, is where
our trace has to go on into the past. Taking the input nearest to a source, and naming the others, is worth copying.

#### 35. NANDscope, 2026

musabansari-1, created October 2026, https://github.com/musabansari-1/nandscope

Read: README in full. Not run.

It does: compiles a small language through a virtual machine to the machine words of the Hack computer and records every
clock cycle. "Why is this value?" builds a graph of the reads, writes, calculations and branch decisions behind a value in
memory. Two programs can be compared. The levels are linked panels that end at NAND gates. The keyboard is one fixed word
per run, and the screen is "a selected-word illustration".

Mine: cause graphs that include branch decisions, in a teaching page. No pixel as a start and no second run without a cause.

#### 36. rr-dataflow

jrmuizel, 2015 to 2017, https://github.com/jrmuizel/rr-dataflow

Read: the start and the end of the README. Not run.

It does: adds the command "origin" to a debugger that works on recorded runs, "to trace back the contents of a pixel to the
code responsible for it being set". The example goes from a pixel of a web page back to the drawing command, step by step.

Mine: tracing a pixel back through a recorded run, one step at a time and by hand, is at least as old as 2017.

#### 37. RootCanal, 2022

Pantea Kiaei and Patrick Schaumont, "SoC Root Canal! Root Cause Analysis of Power Side-Channel Leakage in System-on-Chip
Designs", IACR Transactions on Cryptographic Hardware and Embedded Systems 2022(4), pages 751 to 773,
https://tches.iacr.org/index.php/TCHES/article/download/9839/9342

Read: in part: abstract, sections 1 and 2 and the start of section 3.

It does: finds the gates and moments at which a simulated chip leaks a secret through its power use, then maps each pair of
gate and clock cycle to the assembly instruction that causes the leak or, outside the processor, to the place in the circuit
source (sections 1 and 2).

Mine: the join between gates and program that our trace needs, in the other direction and for another purpose.

## Ideas worth borrowing

All of this section is mine. The sources in brackets are where the idea comes from.

About the check itself:

1. Say exactly what "without it" means. In the work I read, a check by running again puts another value in place of the old one: from a good run
   (12, 13, 15), from the opposite branch (14), typed by the user (22) or guessed (27). I saw none that simply leaves out an instruction. For us the
   difference is large. If the game draws the same colour again in each frame, skipping one store leaves the pixel lit, because the earlier store is still in memory. Offer both
   "skip it" and "change what it wrote", and say on the page which one was used.
2. Expect causes of the form "either of two": an OR gate with two ones, two stores of the same colour. Removing one of them changes nothing. Report the
   pair as the cause and each one as part of it (19, 20). AID leaves this case out (15).
3. Expect a stand-in: something else that would have done the job if the real cause had been missing. Hold the stand-in at what it really did, then
   remove the cause (19, Example 3.2).
4. Use two labels and never mix them: "candidate, from the trace" and "confirmed, by running again" (12, Section 6.1).
5. Use three outcomes: the effect is gone, the effect is still there, or no verdict because the program hung or never reached that frame. Set a limit
   on clock cycles (12, 14).
6. Decide what "the same pixel at the same moment" means in a run that has been changed: same clock cycle or same game frame. Compare a few cheap counters
   to notice that the two runs have drifted apart (11, 14).
7. Test each cause against all later links and against the pixel, not only against its neighbour (13, footnote 2; 15, Definition 5.1).
8. Keep the check cheap. Start from the last snapshot before the event, and work out only what differs from the recorded run (22; the Optima patent; 9).
   Test groups of causes together and halve them (15). Go from coarse to fine (13).

About the trace:

9. At each gate and each instruction, highlight the inputs that decided the result and grey out the others (22, Figure 8).
10. Answer "why is this pixel dark" too, and offer "what single change would have made it lit" (1; 22, JUSTIFY). A trace of writes cannot see a write
    that did not happen, so this needs the flipped-branch test (14).
11. Walk through plain copies without being asked and fold them away. Show few causes at first and more on demand, and let the user ask why about every
    node (1, 2, 3, 8).
12. Keep "the code that was running when this spot was drawn on the screen" apart from "the code that stored this pixel" (6).
13. Keep what only keeps the machine going, such as the clock, the fetch and the reset, apart from what carries the reason (21).
14. Merge the same signal in the same cycle into one node (28).

About the display:

15. Give one plain sentence first, then the chain, then a picture before and after. Cross out a link where the flow stopped (3, 4).
16. For the circuit part use one column per clock cycle with values on the links (26). For the transistor part use one line per step with node, new value,
    time and delay, ending at an input (30).
17. Keep the tree of causes that the user has opened, so that one can go back to an earlier point (25). Show the changed run as a branch beside the
    original run, which stays untouched (10, 22).

## What I did not cover

- Not read: Korel and Laski 1988 (record checked only); the original papers of Halpern and Pearl; the article of 2020 on rr and Pernosco (refused by the
  server); the CHI '95 paper on ZStep; the journal version of Beer and others.
- Read only in passages: the Whyline versions of 2009 and 2010, rr, and FVDebug. Of AID and of Causal Testing I have not read the evaluation.
- The manuals of Verdi, SimVision, Questa and JasperGold were blocked or are not public. These products may do more than this file says. This is the largest
  hole, because they are the most likely place for a trace that crosses from software into the circuit.
- The claims of the patents are not read, and nothing here is a legal opinion.
- No tool was run by the first reader; the review ran two (entries 31 and 33).
- Not searched: patents outside hardware debugging; work in other languages than English; emulator debuggers beyond two searches; the literature on fault
  simulation, which has long experience with running a circuit again with one change; failure analysis of finished chips beyond one abstract.
- Downloaded but not read: Zhang, Gupta and Gupta, "Locating Faults Through Automated Predicate Switching" (2006); Zeller, "Causes and Effects in Computer
  Programs" (2003, arXiv cs/0309047); Chockler, "Causality and Responsibility for Formal Verification and Beyond" (2016, arXiv 1608.07879); O'Callahan and others,
  "Lightweight User-Space Record And Replay" (2016, arXiv 1610.02144); US 12,032,887 B2, "In-graph causality ranking for faults in the design of integrated circuits".

## Search log

All with the same web search tool, on 23 December 2026, in this order, as typed.

1. `Ko Myers "Designing the Whyline" debugging interface asking questions about program behavior CHI 2004 PDF` (found)
2. `Ko Myers "Extracting and answering why and why not questions about Java program output" TOSEM 2010 PDF` (found)
3. `Pernosco click on a pixel in screenshot find when it was painted dataflow history value` (nothing relevant; I went to the vendor's pages directly)
4. `zoomable visual simulation whole computer from pixels to source code to instructions to logic gates to transistors, click a pixel and ask why` (whole project; nothing that does it, only circuit simulators drawn with pixels, which I did not open)
5. `Burg Ko Ernst "Explaining Visual Changes in Web Interfaces" UIST 2015 Scry PDF` (found)
6. `Zeller "Isolating Cause-Effect Chains from Computer Programs" FSE 2002 PDF; Cleve Zeller "Locating Causes of Program Failures" ICSE 2005 PDF` (found)
7. `Verdi temporal flow view trace active driver back in time cause of signal value waveform debug` (copies of guides by third parties, Synopsys pages)
8. `"Explaining Counterexamples Using Causality" Beer Ben-David Chockler Orni Trefler CAV 2009 hardware waveform red dots` (found)
9. `Agrawal Horgan "Dynamic Program Slicing" PLDI 1990 PDF; Korel Laski "Dynamic Program Slicing" Information Processing Letters 1988` (Agrawal and Horgan found; no free copy of Korel and Laski)
10. `causality tracing RTL simulation waveform root cause backward dataflow open-source tool hardware debugging paper dynamic slicing Verilog` (ChiselTrace, RTLDetective, FVDebug)
11. `counterfactual re-execution verify dependence by re-running program without statement "predicate switching" implicit dependence debugging Zhang Gupta` (two papers by Zhang and others)
12. `Burg Bailey Ko Ernst "Interactive Record/Replay for Web Application Debugging" UIST 2013 Timelapse Dolos PDF` (found)
13. `ChiselTrace dependency tracing Chisel dynamic program slicing arXiv typed debugging hardware` (found)
14. `Cleve Zeller "Locating Causes of Program Failures" ICSE 2005 cause transitions pdf` (found)
15. `patent "active trace" debugging hardware description languages trace statement that caused signal transition back in time SpringSoft Novas temporal schematic fan-in` (US 6,546,526)
16. `RenderDoc pixel history click a pixel see every draw that modified it debug shader; PIX pixel history "why is this pixel"` (found)
17. `NuzzleBug debugging block-based programs Scratch interrogative debugging why questions omniscient ICSE 2024` (found)
18. `trace symptom from program output through instructions and microarchitecture down to gates cross-layer causality explanation tool counterfactual fault injection re-simulation` (crossing levels; no tool with the full chain)
19. `Tetrane REVEN timeless debugging framebuffer pixel memory history backward taint "framebuffer"` (REVEN documentation; no link from a pixel to the history)
20. `Beer Ben-David Chockler Orni Trefler "Explaining counterexamples using causality" pdf Halpern Pearl RuleBase PE trace viewer red dots full text` (the same as 8)
21. `JasperGold Visualize "Why" button signal value at cycle cause highlight fan-in "what-if" freeze replot counterexample debug` (no manual from the vendor; FVDebug, HyperVis)
22. `Cadence Indago debug root cause analysis trace back in time cause of signal value embedded software hardware synchronized debug` (Indago slides)
23. `interactive web page runs a game on a CPU simulated at transistor level in the browser, zoom from screen to source code to logic gates to transistors, explains cause of a pixel` (whole project; nothing that does it; Visual 6502, go6sim, nandgame)
24. `"causal testing" OR "interventional debugging" re-execute program with intervention confirm root cause counterfactual causal chain Fariha Nath Meliou AID SIGMOD 2020` (AID)
25. `actual causality Halpern Pearl explain program execution trace why output value interactive debugger tool counterfactual "program" "actual cause"` (Datta and others, papers by Halpern, Zeller 2003)
26. `Lieberman Fry ZStep 95 reversible animated source code stepper click graphical object to find code that drew it "Bridging the gulf between code and behavior"` (page on ZStep 94; text of the paper not found)
27. `Verdi "Temporal Flow View" training trace active cause register gate-level netlist transition-based "Trace This Value" cycle back driver` (only the quick reference on Scribd)
28. `Whyline for hardware: ask why a signal or register has this value in a processor simulator, interrogative debugging computer architecture education visualization` (no such tool; US 7,516,109, US 7,079,997, US 7,735,066, ChiselTrace)
29. `complete computer simulated in browser from transistors to game, every layer visible, scroll from pixel to transistor, own CPU own compiler own chip layout, "why is this pixel" causal trace` (whole project; gate-to-game, Tiny Logic, Merlin. Corrected in review: gate-to-game was not opened at the time and does the zoom and the first part of the trace, see entry 31)
30. `Johnson Brun Meliou "Causal Testing: Understanding Defects' Root Causes" ICSE 2020 counterfactual experiments program debugging` (found)
31. `IRSIM switch-level simulator "path" command critical path last transition of node user manual transistor network causes` (found)
32. `Retro Debugger C64 65XE NES debugger click pixel VIC display jump to code that wrote memory cell last write PC rewind` (project pages only)
33. `"To Catch a Failure: The Record-and-Replay Approach to Debugging" O'Callahan Huey O'Dell Coatta ACM Queue Pernosco dataflow` (record found, text refused)
34. `cross-layer dynamic slicing software and hardware together trace program variable into processor RTL signals gates co-simulation backward slice hardware/software debugging paper` (crossing levels; no paper with the full chain; IBM paper of DATE 2014)
35. `C64 Debugger slajerek manual "Memory map" click cell "last" write code address "VIC Display" mouse cursor raster pixel "jump" shortcuts readme` (manual found)
36. `NES or Game Boy emulator debugger click on screen pixel find which instruction wrote tile to VRAM last write address "pixel" reverse debugging ROM hacking trace back to key press` (nothing relevant beyond stops on memory writes)
37. `from key press to pixel interactive explainer trace full causal path through program, CPU instructions, logic gates and transistors live simulation "every layer"` (whole project; nothing relevant, mostly explainers of neural networks)
38. `gate-level netlist simulation debugging tool trace back which gate input caused output transition, remove event and re-simulate to confirm cause, educational logic simulator explain why output is 1` (no such teaching tool; quick reference of Verdi, US 10,025,895)
