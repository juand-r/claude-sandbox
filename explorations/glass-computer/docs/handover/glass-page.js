export const meta = {
  name: 'glass-page',
  description: 'Build the finished page on the working core: time strip, marks, answers, two worlds and front in parallel; then three critics; then a finishing pass',
  phases: [
    { title: 'Build', detail: 'time and data, marks on the chip, answers, two worlds, front of the page' },
    { title: 'Critics', detail: 'first-time visitor, fact checker, breaker' },
    { title: 'Finish', detail: 'repair and polish' },
  ],
}

const ROOT = '/home/user/claude-sandbox/explorations/glass-computer'
const REPORT = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    interface: { type: 'string', description: 'what other modules can call, exactly, where it differs from docs/PAGE_MODULES.md' },
    how_to_run: { type: 'array', items: { type: 'string' } },
    checks: { type: 'array', items: { type: 'string', description: 'what was checked and the numbers seen' } },
    pictures: { type: 'array', items: { type: 'string', description: 'path of a screenshot and what it shows' } },
    not_done: { type: 'array', items: { type: 'string' } },
    problems_in_other_parts: { type: 'array', items: { type: 'string' } },
  },
  required: ['summary', 'files', 'interface', 'how_to_run', 'checks', 'pictures', 'not_done', 'problems_in_other_parts'],
}

const ABOUT = `
You work on the project in ${ROOT} (cd there first): a web page that shows one complete simulated computer chip while it runs a falling-blocks game. The visitor
can zoom from the picture down to single transistors, but the heart of the page is the question "why is this pixel lit", answered back to a key press, with every step tested by running the machine again
without it. The page is made for one person who asked to be amazed, who is a careful researcher, and who dislikes hype, clutter and untrue sentences.
`
const COMMON = `${ABOUT}
Read first, completely: docs/WORKING_RULES.md, docs/PAGE.md (what the visitor sees), docs/PAGE_MODULES.md (which file does what, the interfaces, who may change what, rules for working at the same time), docs/WHY.md, docs/DIVE.md,
docs/NOTES.md, web/README.md and web/NOTES.md, why/README.md if it exists, and all of web/src/. docs/ARCHITECTURE.md is the contract for everything below the page: read the sections you need.
An earlier attempt may have left files of your part: look first, and continue from them. Other workers are active in the same folder. The page's first author is finishing its tests and web/README.md at this moment;
leave web/tests/page.test.mjs, web/README.md and web/standin/ alone until web/README.md says how to build the finished page or half an hour has passed. The game (game/blocks.pane), the chain of causes (why/) and the drawing (layout/) are still being improved by others: use what is
there, never depend on a detail of it (a line number, a count, the place of a unit), and rebuild the stand-in data with web/standin/make.mjs when the game has changed. Recorded games are in tests/runs/ (their format: docs/ARCHITECTURE.md, 7.6). Keep to the ownership table of PAGE_MODULES.md; what you need from others goes to web/REQUESTS.md, where the
lead writes too. Look into it every twenty minutes or so.

What the place of publication allows is written in docs/NOTES.md (04:10). The page becomes ONE file of at most 16 MB, built by web/build.mjs, with no request to any other server.
The look that exists (a photograph of a real die, natural metal tones, calm) is right. Keep it and build on it. Before you decide how something looks, make it, take a screenshot, and look at it with a critical eye:
would a very good designer sign this? Take screenshots at 1440 x 900, 1024 x 700 and 390 x 844. There is no GPU here, so rendering is slow; that says nothing about real machines, but count draw calls and
rectangles (web/tests/cost.mjs) and measure the JavaScript time per frame.
The machine has 4 cores shared by several workers: at most one long job at a time, long ones in the background with a log, started with nice. It may be restarted at any time, so keep files in the project up to date.
Do not use git. The lead commits.
Text on the page: plain, short, true, no exclamation marks, no praise, no em dashes, no italics. Never call anything new or first (docs/prior_work.md). Everything the page says about the machine is computed or checked, not typed in.
Tests go to web/tests/. Your final report is data for the lead: exact, plain about what is missing.
`

phase('Build')
const PARTS = [
  { key: 'time', prompt: `YOUR PART: "time" of the ownership table: the core, the time strip, the data and the one file. The core works already (past.js, past-worker.js, travel.js, lens.js; test web/tests/past.test.mjs). In this order:
1. The time strip of docs/PAGE.md section 2 with the interface of PAGE_MODULES.md section 3. A thin, quiet instrument along the foot of the window: one lane per key, presses as bars, now at the right end, the seconds marked. Dragging goes back
   through the machine's past while the whole chip follows, wires included; letting go leaves the machine standing there. A handle shows the moment; "Back to now" appears only in the past. The wheel over the strip changes how much time it shows, from ten seconds to
   the whole run. One instruction and one tick back and forward, by button and by key (instruction: comma and full stop; tick: the same with Shift). A sleeping machine is skipped: one instruction back means the last one that was carried out. Who pressed (the visitor or the
   recorded player) can be seen at a glance. It works with a finger and with the keyboard alone, and screen readers get sensible words.
2. The past in slow motion: below about 30 cycles per second engine T takes over from any moment, also in the past, and stops at the present. Every cycle of T is compared with G as now.
3. "Compute every transistor": a switch with which the whole game runs on engine T alone (tsim, WebAssembly), as fast as it can, with the speed it really reaches shown. If it is too slow in the page to be fun, say how slow, and show it anyway: it is the truth about
   300 thousand transistors.
4. Data: the page uses the real circuit, the real game (game/blocks.pane, its recorded runs in tests/runs/ as soon as they exist) and, as soon as layout/ has assembled the whole chip, the real drawing. One command makes all page data from build/ (web/export.py is the
   beginning); until then the stand-in drawing stays, and the page says so in the panel "What is real here". Store large tables compactly. Report the size of the page by part, the time from opening the file to the first picture, and to the first answer.
5. The loop: no frame may wait for the worker; JavaScript below 5 ms per frame on this machine when it is idle (measure in the profile, not in wall time under load). A lost WebGL context is restored. After a tab was hidden the game goes on where it stopped.
6. The look of the picture memory while a run is replayed or dragged: the picture must never flash or tear.
Tests: the state after a recorded game has the same hash in the page as in the native build (ARCHITECTURE section 6, item 9); dragging back and forward a hundred times gives identical states; no key press is lost or doubled at any speed; the one file works from disk and inside a sandboxed frame without
network. Bring web/README.md up to date for all modules.` },
  { key: 'marks', prompt: `YOUR PART: "marks" of the ownership table: colour on the chip that means something, and the picture itself.
First, within your first half hour, make a plain working version of every function of marks.js in PAGE_MODULES.md section 3, so that the answers and the two worlds can be built on it while you go on. Then make each of them beautiful.
1. Grey. With marks.grey at 1 the chip looks like an old silver print of the same photograph: all structure still there, calm, and dark enough that one marked wire anywhere on it is found at once, at every zoom. The picture on the screen goes grey too, but stays readable as a picture.
2. Groups. Nets with everything that belongs to them (all metal, the vias, the poly and the transistor gates they drive), gates, single transistors with source, drain and channel, rows of the program, memory cells, pads. A marked thing keeps showing its value. Thousands of nets at once
   must cost no more than a few: values and marks live in small textures, not in geometry. From far away, where a wire is thinner than a pixel, a marked wire must still be seen: that is the most important demand of all, because the story of an answer is told from there.
3. The wave: steps light up one after the other along the way of a signal, with a bright front and a tail that stays. It must read as one movement from the first gate to the last.
4. Pixels by owner (up to about sixty colours), one of them lifted.
5. Two worlds: for every net, line, RAM bit: the same, high only in a (amber), high only in b (teal). In grey. Again one single differing wire on the whole chip must be found at once: give it a glow that has a least size on the screen.
6. The thread: a hairline through the places of a story with numbered stops, drawn above the chip. It bends gently, avoids the controls and the panel, numbers never overlap, a stop outside the window is shown at the edge with an arrow, and a stop can be clicked (thread.on).
   At every zoom it says "this belongs together" without hiding what lies under it.
7. Labels: names of nets on the wires in the view of the gates are brown on beige and cannot be read; the names of units in the processor view are too dim. Labels give way to marks and thread. Around the die lies a faint coloured rectangle with hard edges
   (seen in the view of the whole chip at 1440 x 900): the die should lie on plain dark ground.
8. The real chip: when layout/ has assembled it, the picture must be right for its drawing too, with some 5 metal layers of real routing. Look at every zoom level with care.
Tests: a marked net lights exactly its shapes; one differing net anywhere changes at least so many screen pixels in the view of the whole chip that a person sees it; cost per frame in every mode; grey and normal differ in nothing but colour.` },
  { key: 'answers', prompt: `YOUR PART: "answers" of the ownership table: docs/PAGE.md section 3. web/src/answer.js is a first version that proves that everything below it works: a click on a pixel gives a story, and its checks come in one after the other.
This is the most important part of the whole project. Someone clicks a pixel, and within a second they read a sentence that tells them they did this, with a key, four seconds ago. Then the steps, the source lines with their numbers,
the tests that come in one after the other, the line across the chip, and the flight along it from the key to the light. Every sentence must be true and must be understood by somebody who has never programmed; the details are there for those who have.
1. The panel: question, answer, steps with source line, values, time and test; other reasons as short links that open their own steps; the line that says what lies between the key and the pixel (past.chain), with the exact definition one click away. While something is being worked out the
   panel says what, and nothing jumps when it arrives. The world without the key press as a small second screen beside the answer (check().screen), with the number of pixels that would be different.
2. On the chip: grey, the pixel in its own colour, the thread with the numbers of the steps. Clicking a step flies to its place, puts the machine at its moment (travel.to), marks the gates that decided it and lets the signal run through them as a wave. The numbers in the source line
   are the numbers on the wires at this moment, and the visitor can see that.
3. "Follow it from the key to the pixel": one camera flight of about twenty to thirty seconds along the whole chain, forwards in time: the pad, the two flip-flops, the moment the program looks at the key, the variable, the adder, the memory, and at the end the pixel lights up in full colour. This is the
   picture people will remember. Compose it: few words, each at the right place, long enough to be read; speed that breathes; the wave in every station made of the wires that really carried this press (past.chain gives them cycle by cycle). It can be paused, left at any moment, and replayed.
4. Questions about a variable (clicking a number in the working memory) and about dark pixels work the same way.
Until the marks worker has the real thing, use the plain functions of marks.js. Work with real stories from real games (the recorded player makes them), at least sixty of them, long and short ones, dark pixels, pixels of the frame, score digits, the preview of the next piece, pixels after a cleared line, the title and
the game over screen. Read each one aloud, as a stranger. /tmp/claude-0/s/546766729242/scratchpad/lead/stories.mjs prints answers for random pixels of a recorded run in node (node stories.mjs RUN COUNT SEED). If a story reads badly because of why/, write it to web/REQUESTS.md with the example; if it is wording that can be solved on the page, solve it there. Time from click to first sentence, and to the last test, for all sixty.` },
  { key: 'worlds', prompt: `YOUR PART: "worlds" of the ownership table: two worlds on one chip, docs/PAGE.md section 5 and docs/WHY.md section 9. web/src/worlds.js is empty; past.split() gives everything that is needed (see past.js, why/worlds.mjs and web/tests/past.test.mjs).
World a is the recorded run. World b is the same run with one change: a key press taken out, or another key in its place. The page needs a second engine G for world b, which runs in step with the first one.
What the visitor should see and not forget: at first one single wire differs on the whole chip. Then a flip-flop, a word, and in the program two rows light up instead of one, because the two worlds have begun to carry out different instructions. Then a number in memory, and then the
picture. And the count of differences grows in a way one can watch on a logarithmic clock, from the first microsecond to many seconds.
1. The lens "worlds": grey chip, differences in two inks (marks.differ), two small screens beside each other, the second strip with logarithmic time as a slider and a curve of how much differs, the four marks on it (first wire, where the ways part, first variable, first pixel), each a place to fly to at its moment. A
   sentence says what is seen at each of them, with real names and numbers.
2. The way in: the lens opens with one composed movement of about fifteen seconds that shows exactly this growth, starting at the pad, and can be left at any time. Then the slider is the visitor's.
3. Another key in place of the press. Go on from here in the other world: world b becomes the run (Split.adopt), and the game is played on from there. If the worlds meet again, the page says when, and that from there on the press has left no trace.
4. In slow motion both worlds are computed by engine T, and the difference spreads from gate to gate inside one clock cycle.
5. A third kind of change, if 1 to 4 are good: a broken chip. In the card of a gate stands "Hold its output at 0" and "at 1"; world b is the same game on a chip with this one fault, from a chosen moment on (hw/forced.mjs and hw/README.md, "The variant for a broken chip"; build/gates_forced.wasm). Some faults change nothing, some
   stop the machine, a few change only something small and strange. The page says which of these it is.
Until the marks worker has the real thing, use the plain functions of marks.js. Try it on at least twenty different presses of real games, including some that change nothing in the end, and presses by the visitor just now (the interesting time is then short: say so, and let time run on in both worlds if the visitor wants).` },
  { key: 'front', prompt: `YOUR PART: "front" of the ownership table: the first ten seconds, the screen by cause, what is real here, and all controls, words and sizes.
1. The first ten seconds, docs/PAGE.md section 1. Within one second of opening, the whole chip with the game on it. A small ring sits on one lit pixel of the falling piece and moves with it, a short hairline leads to the words "Why is this lit?". A click on the ring or on any pixel asks (lenses.open("answer", { x, y })). The ring
   is seen by everybody and annoys nobody; after the first answer it is gone. Taking over the game with a key is just as clear. The recorded player hands over and takes back without a jump that confuses.
2. The screen by cause, docs/PAGE.md section 4: causes.js, a lens. Everything grey, every pixel in the colour of the key press that is responsible for it, the same colours in the time strip (strip.colours). Pointing at one lifts the other. The picture fills in while the worker finds it. A short legend in words, with the exact
   meaning one click away: the most recent press without which this pixel would look different now; grey: no single press. Load the skill "dataviz" before you choose the colours. A click on a pixel opens its answer, a click on a press the two worlds.
3. "What is real here", docs/PAGE.md section 8: real.js, a panel. The count of compared cycles runs along (past.compared). The numbers of the checks come from results/checks.json (results/README.md says what is in it; the lead fills it in; entries whose amount is null are left out). Do not type a number in that nobody has measured. The page data needs this file: ask the time part to add it. Say which drawing and which transistor netlist the page is using.
4. Controls: the zoom ruler (its names overlap and are cut), the tools at the top, the transport with the strip at the foot (the strip itself belongs to "time"), the card, the panels, sound. On an upright phone the game can really be played, the strip can be dragged, and an answer is a sheet that leaves the chip visible. From 360 px width to 2560. Keyboard alone, screen
   reader names, visible focus, reduced motion.
5. The guided dive (docs/DIVE.md) with the real game: check every caption against the machine, keep it to about ninety seconds, and end it in the question "Why is this lit?".
6. All words of the page together: read them as one text. Same thing, same name, everywhere.` },
]
const built = await parallel(PARTS.map(({ key, prompt }) => () => agent(`${COMMON}\n${prompt}`, { label: key, phase: 'Build', schema: REPORT })))
const JOINT = 'Reports of the builders:\n' + PARTS.map(({ key }, i) => `${key}: ${JSON.stringify(built[i])}`).join('\n')

phase('Critics')
const FINDINGS = {
  type: 'object',
  properties: {
    verdict: { type: 'string', description: 'in a few sentences: how good is it, and what holds it back most' },
    findings: { type: 'array', items: { type: 'object', properties: {
      title: { type: 'string' }, weight: { type: 'string', enum: ['must fix', 'should fix', 'nice to have'] },
      where: { type: 'string' }, evidence: { type: 'string', description: 'steps to repeat, screenshot path, measured numbers' }, suggestion: { type: 'string' } },
      required: ['title', 'weight', 'where', 'evidence', 'suggestion'] } },
    good: { type: 'string', description: 'what must not be changed' },
  },
  required: ['verdict', 'findings', 'good'],
}
const RULES = `The machine has 4 cores shared by several workers and no graphics card: drawing is slow here and fast on real machines, so do not judge the speed of drawing by the clock. Do not use git, do not change any file of the project; notes and pictures go to /tmp/claude-0/s/546766729242/scratchpad/critics/. ?still in the address stops the loop, glass.frame(dt) then draws one picture.`
const critics = await parallel([
  () => agent(`${ABOUT}
YOUR PART: you see this page for the first time. Do not read any document or source of the project before you have used the page; afterwards you may read docs/PAGE.md. Build it with "node web/build.mjs build <file>" (or "standin" in place of "build" if that data is not complete), open the file with Playwright on a desktop size and on a phone size, and use it as three people would:
a curious person who has never programmed, a chip designer, and a busy researcher who gives it two minutes and dislikes hype. Take a screenshot at every step and look at each. What do they understand, where do they stop, what do they never find, what looks unfinished or ugly, what is
slow, which words are unclear? Follow at least ten answers to the end, watch the flight from the key to the pixel, colour the screen by key press, open two worlds for three presses, take the guided dive. Compare with the two closest works, whose pictures are in the folder
/tmp/claude-0/s/546766729242/scratchpad/prior/review (nbn/docs/images and oneshots/runs/gate-to-game/preview), and say where ours is weaker. Be hard and specific: at most twenty-five findings, sorted by weight.
${RULES}`, { label: 'first-time visitor', phase: 'Critics', schema: FINDINGS }),
  () => agent(`${COMMON}
YOUR PART: the fact checker. List every sentence, number, label and unit that the page can show (source text and running page), and check each against the sources: the data files, the documents, the engines, a calculation of your own. Units, counts of transistors and gates, sizes, speeds,
times in answers, "tested" labels, claims about what is simulated by what, names of layers and parts, links to other works. For at least thirty answers and ten splits into two worlds, check by your own separate run (engines E and G in node) that what the page says is what happens. Check that
the wires shown as high are high in engine T for a sample of moments and places, that a wave lights the wires that really decided the bit, and that the drawing on the page is the checked chip.
${RULES}
${JOINT}`, { label: 'fact checker', phase: 'Critics', schema: FINDINGS }),
  () => agent(`${COMMON}
YOUR PART: the breaker. Try to break the page and to make it slow. Fast and strange input, keys held during a jump in time, an answer asked during an answer, two worlds during a dive, a resize and a turn of the phone at every moment, tab hidden for a minute, thirty minutes of play (memory, history size, strip), a lost WebGL
context, a small texture limit (4096), a device pixel ratio of 3, reduced motion, keyboard only, touch only, screen reader names, a game over during time travel, going on from the past many times. Measure the start time, JavaScript time per
frame in every mode, memory after ten and thirty minutes. Check it inside the viewer of the publication place with the skill "anthropic-skills:artifact-emulator" if you can load it; it is set up in /opt/frame-emulator.
${RULES}
${JOINT}`, { label: 'breaker', phase: 'Critics', schema: FINDINGS }),
])

phase('Finish')
const finished = await agent(`${COMMON}
YOUR PART: the finishing pass. You own all of web/ now. Three critics have used the page; their findings are below. Repair everything that must be fixed and what should be fixed, in that order, and use your own judgement for the rest; if a finding is
wrong, say why. Keep what they call good. Where a finding is about taste, try it, look at it, and decide. Remove code that nothing uses. Bring web/README.md up to date. Run all tests of web/. At the end build the page and look once more at every mode on three sizes.
Critics: ${JSON.stringify(critics)}
${JOINT}`, { label: 'finishing', phase: 'Finish', schema: REPORT })

return { built, critics, finished }
