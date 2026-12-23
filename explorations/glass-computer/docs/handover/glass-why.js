export const meta = {
  name: 'glass-why',
  description: 'Build the part that answers "why is this pixel lit": history, stories with tested steps, screen by cause, gate-level reasons, two worlds; then test it independently',
  phases: [
    { title: 'Build', detail: 'history, stories and cause map; gate-level reasons and two worlds' },
    { title: 'Test', detail: 'independent tester with its own tracer tries to break the answers' },
    { title: 'Repair', detail: 'fix what was found, then measure on many random pixels' },
  ],
}

const ROOT = '/home/user/claude-sandbox/explorations/glass-computer'
const REPORT = {
  type: 'object',
  properties: {
    summary: { type: 'string', description: 'what works now, in a few plain sentences' },
    files: { type: 'array', items: { type: 'string' } },
    interface: { type: 'string', description: 'the exported functions exactly as built, with argument and result shapes' },
    tests: { type: 'array', items: { type: 'object', properties: { what: { type: 'string' }, command: { type: 'string' }, result: { type: 'string' } }, required: ['what', 'command', 'result'] } },
    numbers: { type: 'string', description: 'measured speeds, counts of outcomes, with how they were measured' },
    problems: { type: 'string', description: 'what is not finished, not verified, or was found wrong in files of others' },
  },
  required: ['summary', 'files', 'interface', 'tests', 'numbers', 'problems'],
}

const COMMON = `
You work on the project in ${ROOT} (cd there first). It is a computer that one can see all the way through: a RISC-V
processor with memory, program and screen on one simulated chip, which runs a falling-blocks game written in a small
language made for it. The heart of the project is the answer to the question "why does this pixel look the way it does",
traced back over many instructions to a key press, with every step tested by running the machine again without it.
That combination was not found in prior work (docs/prior_work.md), so it has to be right, and it has to be a pleasure to read.

Read first, completely: docs/WORKING_RULES.md, docs/ARCHITECTURE.md, docs/WHY.md (your specification), docs/LANGUAGE.md,
emu/README.md if it exists and emu/machine.mjs (engine E, with a traced mode made for this job). Then the section
"Ideas worth borrowing" near the end of docs/prior_work/why-questions.md.

Other workers are building other parts at the same time in the same folder: the compiler (lang/), the game
(game/blocks.pane, comes later than the compiler), the page (web/), the circuit and engine G (hw/, build/gates.*),
the layout. Do not edit their files. Report problems you find in them. The compiler may change a little while you work.
Until the game exists, write small Pane programs of your own as test material, in tests/why/, that have the same
patterns a falling-blocks game has: a board array, a moving piece that is erased and painted again on every move, automatic
repeat of a held key, a score, a clock-driven fall, a game over and a new start. As soon as game/blocks.pane compiles, use it too,
with the recorded runs in tests/runs/ if there are any.
Machine load: several workers share 4 cores. Follow the machine rules in WORKING_RULES.md strictly.
Test files belong in tests/why/. Your final report is data for the lead: exact, with numbers you saw, and plain about what is
missing.
`

const STORY = `${COMMON}
YOUR PART: the history, the stories, their checks, and the screen by cause. Specification: docs/WHY.md sections 1 to 5, 7 and 8.
Files: why/history.mjs, why/why.mjs, why/causemap.mjs, why/README.md. Plain ES modules without dependencies that run in node and in a
web worker unchanged (no fs, no process in them).

Write why/history.mjs FIRST and quickly, because another worker builds on it at the same time. Its interface is fixed:

    class History
      constructor(image, options)      image: compiled program (ARCHITECTURE 7.1). options: { snapshotEvery = 2**20 }
      setKeys(bits)                    applies from the next cycle on, recorded
      advance(n)                       run n more cycles
      cycle                            present cycle
      machine                          engine E in the present state (read only for others)
      keyEvents                        [[cycle, bits], ...]
      stateAt(cycle) -> Machine        a fresh engine E in the state before that cycle, free to run on
      keysAt(cycle) -> bits
    presses(history) -> [{ index, key, down, up }]      one entry per press of one key, up = Infinity while still held
    replay(history, change, from) -> { machine, advanceTo(cycle), faulted }
        a second run that starts from the recorded state at cycle "from" and follows the recorded key list, altered by change:
        null | { press, instead: null | key } | { skipWriteAt: cycle } | { flipAt: cycle }
        skipWriteAt: the instruction that runs in that cycle does not write (its register or memory write is dropped, once)
        flipAt: the conditional branch that runs in that cycle goes the other way, once
Engine E runs in step with the machine on the page, so advance must cost little more than engine E itself. Snapshots plus
written-bytes records must stay small: measure memory for ten minutes of play and say the number.

Points that need care:

1. Exact dependence. Every edge in the graph must be a real dependence of this run: which statement instance wrote each
   value that a statement instance used, byte by byte, through registers, stack, globals and arrays. The unit is the
   statement instance, one execution of one statement (docs/WHY.md section 3). Multiply and divide run in runtime
   routines without a statement: they belong to the statement that called them.
2. The last-change rule. The first step is the store that last changed the pixel's colour, not the last store that touched
   it. Likewise for variables: the write that last changed the value. The game erases and repaints a moving piece
   within one tick: the repaint is then the store that changed it, and that is right, because without it the pixel would be dark.
3. The search for the story: cheapest path to a key press through the graph, costs in docs/WHY.md section 4. Expand the
   graph lazily, tracing one-second windows only when they are needed. Tune the costs by reading many stories; you may
   change them, and WHY.md section 4 is then wrong, so tell me the new values. A story must be short: aim at three to six
   steps on the main line, folding repeats and skipping passing and copying.
4. Words. Think of the person who clicked: curious, maybe not a programmer. Each step carries "text", one plain sentence in the
   past tense that says what happened, built from the statement's comment in the program where there is one, from the names
   and values of the variables, and from the time ("3.2 seconds earlier"). It also carries the source line and the
   values with their names, so that the page can show 4 = 5 - 1. Do not invent meaning that is not in the program: a sentence may
   use the comments, names and values, nothing else. Print stories for forty random pixels, read them as that person would, and rework
   the wording until they are good. Put ten examples in why/README.md, picked at random, with the bad ones left in.
5. Side branches: why this column, why this row, why this colour, as far as the address and value parts of the store allow it.
6. The checks, docs/WHY.md section 5, with exactly the three outcomes. checkStep gives also the whole screen of the changed run at
   the same moment, and for a key press the count of pixels that differ.
7. Dark pixels, and the "either of two" case, as in section 5.
8. Screen by cause, section 8: causeMap(history, cycle, onProgress), most recent press first, with the early stop when the changed
   run falls back into the recorded state. Test it against the definition by brute force on short histories.
9. Speed on this machine: the first answer for a moment in the last 30 seconds should come within about a second, before the checks.
   Measure and report the median and the worst of many.

Tests must include: random programs or random moments where every edge of the dependence graph is tested by an independent
method, for instance by changing the written value in a second run and looking whether the claimed reader sees the changed
value, and whether readers that are not claimed do not see it; the last-change rule against a brute-force record of all
writes; presses against the key list; causeMap against brute force.`

const WORLDS = `${COMMON}
YOUR PART: from a step down to the gates, and two worlds on one chip. Specification: docs/WHY.md sections 6 and 9, and
docs/ARCHITECTURE.md sections 3, 4 and 7. Files: why/wires.mjs, why/gates.mjs, why/worlds.mjs. Plain ES modules without dependencies
that run in node and in a web worker unchanged; the caller passes in the compiled WebAssembly module, build/gates.json and
build/netlist.json. Another worker writes why/history.mjs at this moment, with this interface, which you use:

    class History: constructor(image, options), setKeys(bits), advance(n), cycle, machine, keyEvents, stateAt(cycle) -> engine E, keysAt(cycle)
    presses(history) -> [{ index, key, down, up }]
    replay(history, change, from) -> { machine, advanceTo(cycle), faulted }   change: null | { press, instead: null | key } | ...

Until it exists, start with the parts that do not need it.

1. why/wires.mjs, class Wires: takes the state of an engine E machine (registers, RAM, pc, counters, key synchronisers), loads it into
   an engine G instance, settles, and gives the settled value of every net of the chip: all nets of build/netlist.json from G's
   words, the nets inside the RAM and ROM blocks (word lines, bit lines, storage nodes, named as in ARCHITECTURE 7.2) and the
   nodes inside cells, worked out from the equations in hw/cells.py and hw/macros.py. hw/cells.py is the single source of truth for cells.
   Do not copy the equations by hand into JavaScript: generate a small data file from hw/cells.py (say how in the report) and
   evaluate from that. Test every net value against engine T (tsim/, transistor level) on the schematic netlist for a number of random
   cycles: every node of the chip, not a sample. That test is important: it says that what the page colours is what the transistors do.
2. why/gates.mjs, reasons(...): docs/WHY.md section 6. Input: net values of one cycle and a target (a net, or a RAM bit or register
   bit written at the end of this cycle). Output: the set of nets, cells and, per cell, the transistors on the chosen conducting chains, and the
   ends (state bits, keys) where it stops, plus the order in depth from the ends to the target so that the page can light it up as a wave.
   Rule for choosing among several conducting chains: fewest new nets. For a RAM or ROM read go through the block: the storage
   node or the ROM transistor, the word line, the decoder. For a RAM write go through the word line, the write drivers and the data.
   Test that the set is sufficient: give all state bits outside the found ends random values, evaluate the circuit again,
   and the target must stay. Do this for thousands of random pairs of cycle and target. Report the distribution of sizes:
   how many gates and transistors decide one pixel bit, compared with the whole chip.
3. why/worlds.mjs, class Worlds: docs/WHY.md section 9. World A is the recorded history, world B the changed one (a press removed,
   or another key pressed instead). Give: advance both together from the press on; the state of both at any later cycle; the set of nets
   that differ at a cycle, with the value in each world; the run of instructions of both worlds inside one tick, aligned so that the page can
   show where the ways part and where they meet again, with source lines; firsts(): the first wire, the first instruction where the ways
   part, the first variable with another value, the first pixel, each with its cycle; curve(): numbers of differing named wires, register bits, RAM
   bits and pixels at about eighty moments spaced evenly on a logarithmic time axis from one cycle after the press to the present; and whether and
   when the two worlds became equal again. Use engine E for running, and engine G only for the cycles whose wires are wanted.
   Think about what a viewer wants to see here, and report ideas and surprises: how a press grows from one wire to a different picture.
4. For a whole story (steps as why/why.mjs gives them, see docs/WHY.md section 7) a function chain(story) that joins the reasons of all its
   steps: how many instructions, gates and transistors carried the key press to the pixel, over how much time. Define exactly what is
   counted and write the definition into the file.
Measure speed in node: time to load and settle one state, time for reasons, time for firsts and curve over 30 seconds of play.`

phase('Build')
const built = await parallel([
  () => agent(STORY, { label: 'history and stories', phase: 'Build', schema: REPORT }),
  () => agent(WORLDS, { label: 'gates and worlds', phase: 'Build', schema: REPORT }),
])
const [story, worlds] = built
log(`stories: ${story ? 'done' : 'failed'}; worlds: ${worlds ? 'done' : 'failed'}`)

phase('Test')
const FINDINGS = {
  type: 'object',
  properties: {
    verdict: { type: 'string' },
    findings: { type: 'array', items: { type: 'object', properties: {
      title: { type: 'string' }, severity: { type: 'string', enum: ['wrong answer', 'misleading', 'crash', 'slow', 'wording', 'missing'] },
      how_to_reproduce: { type: 'string' }, evidence: { type: 'string' }, suggestion: { type: 'string' } },
      required: ['title', 'severity', 'how_to_reproduce', 'evidence', 'suggestion'] } },
    counts: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
  },
  required: ['verdict', 'findings', 'counts', 'files'],
}
const test = await agent(`${COMMON}
YOUR PART: you are the independent tester of why/. You did not write it and you owe it nothing. Two other workers built it; their reports are
below. Do not take a number from their reports as true. Write your own checker, tests/why/independent.mjs, which shares no code with
why/: its own slow, plain tracer on top of a step by step run of engine E (or better, of the plain reference model in tests/emu/), and its own way to run
a changed world, if possible on engine G (build/gates.wasm) in place of engine E, so that a mistake in E cannot hide.

If game/blocks.pane does not exist or does not compile yet, wait for it: poll with a background watcher, at most two hours, and test
with small programs in the meantime. The real test is on the game, on long recorded or generated games that a player could have played.

Check, on at least several hundred random (moment, pixel) pairs spread over several games, lit and dark, falling piece, settled squares, score,
border, text, game over screen, new game:
- every step's statement instance really ran at the stated cycle with the stated values;
- every link between neighbouring steps is a real dependence by your own tracer;
- the first step is the store that last changed the pixel;
- the outcome of every check (confirmed, not needed, no verdict) is what your own second run gives;
- the key press at the end is a real press, with the right key and time;
- causeMap equals the definition in docs/WHY.md section 8 on several moments;
- reasons(): sufficiency, on your own random assignments; worlds: firsts and the curve against a direct comparison of two runs.
Then read sixty stories as a curious person who cannot program, and as an expert who looks for lies. Judge each: true, clear, short, useful?
List the bad ones with their text. Look for traps: a story that ends at a key press although the pixel would look the same without it; a
story that stops too early; a story that blames the clock where the player did something; times that are wrong by a tick; the case of two presses overlapping; a
question asked in the middle of a tick, right after the start, right after a game over, and at a pixel never painted.
Give counts: how many pixels, how many stories end at a key, the outcomes of all checks, and for "not needed" at a main-line step the reason.
You may write only in tests/why/. Do not repair why/ yourself; describe each finding so that the author can repeat it.

Report on history and stories: ${JSON.stringify(story)}
Report on gates and worlds: ${JSON.stringify(worlds)}`, { label: 'independent tester', phase: 'Test', schema: FINDINGS })

phase('Repair')
const repaired = await agent(`${COMMON}
YOUR PART: repair and finish why/. You own all of why/ and tests/why/ now. An independent tester has checked it; the findings are below, with
the reports of the two builders. Confirm each finding yourself first, then fix it at its root, and add the test that would have caught it. If a finding is
wrong, say why with evidence. Improve the wording of stories until sixty random ones on the real game read well: plain, true, short.
Then measure for the report: a script tests/why/measure.mjs, reproducible with a fixed seed, that takes at least 2000 random (moment, pixel)
pairs from several full games (tests/runs/ and the autopilot in game/, if they exist) and writes docs/why_results.md with exact counts: kinds of pixels, how many
stories end at a key press, length of stories, outcomes of the checks per position in the story, how often removing the final key press changes the
pixel, how many pixels a removed press changes after 1, 5 and 20 seconds, the sizes of the gate-level reasons, times to answer (median, 95 %, worst). Say
in that file how each number was obtained and what it does not show. Run it in independent parts so that each takes about a minute. Finally run all tests in
tests/why/ and give the results.

Findings of the tester: ${JSON.stringify(test)}
Report on history and stories: ${JSON.stringify(story)}
Report on gates and worlds: ${JSON.stringify(worlds)}`, { label: 'repair and measure', phase: 'Repair', schema: REPORT })

return { story, worlds, test, repaired }
