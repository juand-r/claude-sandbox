# Why does this pixel look the way it does?

You stop the machine, point at a pixel and ask why it is lit. The answer is a short story that goes from the pixel
back to the key that you pressed. Each step is something that the program really did, and each step can be tested: the
machine runs once more without it, and we look whether the pixel is still the same.

`docs/WHY.md` says what an answer is and why it is defined that way. This file says how to use the modules, what they
return, and how good the answers are.

## Use it

    import { History, presses, explainPixel, explainVariable, checkStep } from "./why/why.mjs";
    import { causeMap } from "./why/causemap.mjs";

    const history = new History(image);              // image: a compiled program, docs/ARCHITECTURE.md, 7.1
    history.setKeys(1);                              // the left key goes down
    history.advance(100000);                         // the machine runs 100,000 cycles

    const story = explainPixel(history, history.cycle, 40, 100);
    story.answer                                     // "Because you pressed the left key 0.1 seconds ago."
    story.steps[1].text                              // "It was painted in this column because ..."
    checkStep(history, story, story.steps[1]).text   // "Tested: without this step this pixel would be dark now."

    explainVariable(history, history.cycle, "board", 7)       the same for a variable or an element of an array
    causeMap(history, history.cycle).owner                    for every pixel the press that it is due to

Everything runs in node and in a web worker, without other packages. Stories, checks and cause maps are plain data and
can be sent from a worker to the page. Nothing here changes the history. It may go on after an answer, and what has
been worked out before is used again.

## Where is what

| file | what |
|---|---|
| `why.mjs` | `explainPixel` and `explainVariable`: which way is told first, and the branches |
| `check.mjs` | `checkStep`: what would be without a step |
| `causemap.mjs` | the screen by cause |
| `history.mjs` | the past of the machine, and runs that differ from it in one thing |
| `graph.mjs` | which executed statement used what which other one had written, bit by bit |
| `program.mjs` | what can be known about a program without running it |
| `search.mjs` | the causes of a statement, their prices, and the cheapest way back |
| `steps.mjs`, `words.mjs` | from a way through the graph to steps, and from steps to sentences |
| `values.mjs` | a statement worked out once more on paper: 4 = 5 - 1 |
| `moment.mjs` | what is compared, and when |
| `gates.mjs`, `wires.mjs`, `chain.mjs`, `fets.py` | from a step down to the gates and transistors, `docs/WHY.md`, section 6 |
| `worlds.mjs` | two worlds on one chip, `docs/WHY.md`, section 9 |

The files of the last two rows explain themselves in their first lines.

## A story

| field | |
|---|---|
| `question`, `answer` | one sentence each |
| `subject` | `{ x, y, colour }` or `{ name, index, value }`. Colours: 0 dark, 1 teal, 2 amber, 3 white |
| `cycle` | the cycle of the question. The answer is about the state before it |
| `moment` | the cycle in which the runs are compared: the end of the same tick, when the program sleeps |
| `steps` | the main line, the latest step first. The last one is a key, the clock or the program |
| `branches` | `[{ title, part, steps }]`, the other reasons: why in this column, in this row, in this place, this colour, this value, at that moment |
| `isNeeded` | would the subject be different at `moment` without the key press at the end of the main line? `null` if there is none |
| `either` | a second press, if the pixel needs one of the two but neither alone. Else `null` |
| `also` | `{ press, value, text }`: a more recent press without which the subject would be different too, although the main line does not lead to it. Else `null` |
| `isInWork` | the question was asked while the program was just painting this pixel. Then nothing can be compared, and `isNeeded` is `null` |

The first step of a branch is the same store as the first step of the main line. It need not be shown again, unless its
`text` differs: a variable can get its value in several steps that matter only for the branch.

Only questions are asked that have an answer of their own. A branch that would only repeat steps of the main line is
left out.

### A step

| field | |
|---|---|
| `kind` | `paint`, `assign`, `store` (into an array), `test`, `key`, `clock`, `program` |
| `text`, `note` | the sentence, and a remark on later writes that changed nothing, or `""`. Names and lines of the program stand between backquotes |
| `cycle`, `pc`, `stmt` | when it happened, the instruction that did it, and its statement in the debug information |
| `line`, `code`, `comment`, `fn` | the line in the program, its text and its comment, and the function that it stands in |
| `by` | only `paint`: the function that is named in the sentence. If all that the caller of a painting function does is to paint, it is the caller: `paint_piece` says more than `paint_square` |
| `values`, `sum` | the numbers that were in play, `[{ name, value }]`, and the calculation as text, `4 = 5 - 1` |
| `result` | `{ name, index, value, before }`: what the statement gave which variable, and what had been there. For a test the value is 1 or 0 |
| `repeat` | `{ count, firstCycle }` if the same statement moved the same variable several times, as when a piece falls row by row. All of them are one step. `cycle` is that of the last one. Else `null` |
| `isMove` | the statement added something to the old value or took something away, as in `x += 1`. The sentence says "had gone from 3 to 2" then, and else "had changed" |
| `source` | `{ name, index }` if the value was handed on unchanged from this element of the same array. For `isInitial` `{ name, index, value }`, the variable itself |
| `repeats` | how many later writes wrote the same value again |
| `bits` | a number if the step is only about these bits of the variable, because the program has picked them out, as in `keys & 1` |
| `change` | what has to be done differently to take the step away, in the form that `replay` takes. `null` if it cannot be taken away |
| `place` | where on the chip: `{ pixel: [x, y] }`, `{ variable, index }`, `{ register }`, `{ instruction }` (its place in the program memory), `{ unit: "timer" }`, or `{ pad }` |
| `press`, `seen` | only `key`: the entry of `presses(history)`, and the cycle in which the program read it |
| `isTick`, `isPause`, `time` | only `clock`: it was a tick that the program had waited for, it was the last tick of a pause, or else the time that it read |
| `isInitial`, `isConstant`, `table`, `loop` | only `program`: a variable that still has its first value, a number that stands in a statement, `{ name, index, value }` in a table, or `{ name, value }` of a loop |
| `part`, `relation` | what the step has to do with the one above it: which of the questions about the pixel, and `value`, `place`, `index`, `test`, or `control` if it says why the statement ran at all |
| `isGuarded` | there were tests on the way to the step above. For the clock the sentence says then that the program looks at every tick whether to do this |
| `via` | the statements between this step and the one above it, which only handed something on |
| `chain`, `exit` | for `chain.mjs`: the instructions behind a repeated step, and from which of them the story goes on |

## A check

`checkStep(history, story, step, { who })` runs the machine again from just before the step, with one thing different:
the write is not done, the test comes out the other way, or the key is not pressed. Then it looks at the same pixel at the
same `moment`. It returns `null` for the clock and for the program itself, which cannot be taken away.

| field | |
|---|---|
| `outcome` | `confirmed`: the pixel is different without the step. `not needed`: it is the same. `no verdict`: this cannot be said |
| `failure` | why there is no verdict: `fault` (the program stops with an error), `unrest` (it does not come to rest within 16 ticks), `work` (the story `isInWork`) |
| `pixelBefore`, `pixelAfter` | the colour or value with and without the step |
| `screen`, `differing` | the whole screen without the step, 128 * 144 colours line by line, and the number of pixels in which it differs |
| `instead` | for a step that is not needed: what gives the pixel its colour without it, `{ cycle, pc, line, code, fn, usual, isBefore }`. `fn` is named as `by` in a step. `usual` is the cycle in which the pixel really got its colour. `isBefore`: this other store really happened, before the step, and nothing would have changed the pixel since then. `null` if it is the same store as in the story, or if the pixel would be as it was at the start |
| `pair` | for a step that is not needed: `{ press, value }` or `{ store, value }`, something that is not needed either, but one of the two is. `value`: the colour without both. For a key the six presses before it and after it are tried, and the last one of the same key |
| `text` | all this in words |

`who(press)`, for all functions with this option, names the one who pressed the key, if it was not "you".

"Not needed" is not a failure. It says that the step is what happened, but that something else would have come to the same
end. If a piece had not moved in one tick, it would have moved in the next one.

## The screen by cause

`causeMap(history, cycle, onProgress, { since })` returns `{ owner, presses, unknown, cycle }`. `owner` has one number for each
pixel, line by line: the most recent press without which this pixel would have another colour, as a place in `presses`, or
-1 if no single press made a difference. `unknown` lists the presses without which the program breaks. `cycle` is the moment of
the comparison.

The most recent press is tried first. `onProgress({ done, total, press, owner })` is called after each one, and the work stops
if it returns `false`. With `since` only the presses after this cycle count, for example those of the present game.
`causeSteps` does the same as a generator, for a worker that has to look at its messages in between.

## The history

`new History(image, { snapshotEvery = 2 ** 20, start })`, `setKeys`, `advance`, `cycle`, `machine`, `keyEvents`, `stateAt`, `keysAt` and
`presses(history)` are described in `docs/WHY.md`, section 7, and in the file. Beyond that there are:

- `replay(history, change, from)`: a second run from the recorded state before cycle `from`, with the recorded keys and one
  change or a list of changes. Besides `{ press, instead }`, `{ skipWriteAt }` and `{ flipAt }` there is `{ writeAt, value }`, which
  writes another number to the register, and `{ flipAt, to }` with the address of the other way. A `pc` in a change makes it
  happen only if this instruction runs in that cycle.
- `fork(history, change, until)`: the changed run as a history of its own, which can be asked in turn.
- `start`: a machine in whose state the history begins, in place of the power-up.
- `history.record(k)`: which bytes the program wrote in second k, and which it changed.

Before you let the visitor ask, let the machine run to the end of its tick (`momentOf(history, cycle).cycle` says where that is).
Then the picture on the screen is finished, and it is the picture that is compared.

## How the story is chosen

The first step is the store that last changed the pixel. From there the graph has many ways back, and all of them are true.
Each link has a price, and the cheapest way is told. The way that is told first leads to a key press:

1. To the most recent press without which the pixel would be different now. This is found out by leaving out the last 24
   presses before the store, one after the other. The way may cost 24 at most, and have 8 steps at most.
2. If there is no such way, to an earlier press that is needed, if the way costs at most 10 more than the cheapest one.
3. Else to one of two presses of which one is needed, among the six latest ones on ways that cost at most 3 more.
4. Else to the cheapest end, a key, the clock or the program. If it is a key, the answer says that the pixel would look the same
   without it.

After that the last 24 presses before the question are tried in the same way, and `also` names the most recent one that was
needed, if the story ends elsewhere.

A branch goes to the nearest end, whatever that is. There is one exception. That a pause was over, or that the program asks
something at every tick, is true but says little. Then the branch goes to a key press, if that costs at most 4 more.

Prices, from `search.mjs`:

| price | for |
|---|---|
| 1 | a value that was used, or that a test looked at |
| 0.2 | handing on: an argument, a result, a copy |
| 0.1 | every local variable that a value went through between the last global one and the store of the pixel |
| 0.01 | one more step of the same statement on the same variable |
| 0.1 | for every second between a deed and its cause |
| 6 | a value that only said which element of an array was read |
| 15, 14 | a loop counter, and to end with one |
| 1 more | if something else would have made up for the value |
| 4 more | if a test looked at something that had not happened: a key that was not down, a variable that nobody had changed |
| 0.3 | from what a statement did to why it ran at all |
| 2 | the same for a test or for the answer of a function. What they looked at says more |
| 0.2 | it ran because of this call |
| 1.5 | it ran because of this test, and 0.3 more for every test further out |
| 3 | it ran because a tick came |
| 1 | it had to wait until a loop before it was over |
| 14, 2 | to end with a number in a table, or with one that stands in the statement |
| 1, 8 | to end with something that the program does once, or with the first value of a variable |

Ways that begin with the moment of the painting cost 1.7 more and those with the colour 0.5 more than those with the row or the
column, because where something is says more to a player. For a dark pixel it is the other way round: what wiped it out counts more
(0.7) than where it was (3).

## What the sentences may say

Only what stands in the program or was measured: comments, names, values and times. The comment of a statement explains what it
did. If it has none, the comment of the variable or of the function is told, once in a story. A number from a table comes with the
comment of the table, and a loop with that of its line or of the constant that says how far it goes. So the comments of a program
are part of its answers, and `game/blocks.pane` is written for that.

## Limits

- A story tells what happened, not what did not happen. If a key press kept the program from doing something, no executed
  statement leads back to it. Then the story ends elsewhere, and `also` names the press.
- That a key was let go is not told as a cause, only that it was pressed.
- `also` and the search for needed presses look at 24 presses. An earlier one that was needed can be missed.
- "`column` had gone from 3 to 5 in 2 steps" names all steps of one statement in one direction. Steps back begin a new sentence.
- Most steps in the middle of a fall are "not needed", because the piece would have moved a tick later. The check of the key
  press is the one that matters.
- A number that stands in the painting statement itself, as in `screen[40] = 3`, is not told as a reason. The first step shows
  the line.
- The words are made for programs like this game. A program without comments gets stories that are true but dry.

## Numbers

Measured with the recorded games in `tests/runs/`, in node v22.24.0, on 4 cores that were busy with other work at the same time
(load 20 to 28). So there are two times: what a visitor would have waited, and what the processor worked on it.

### Are the answers right?

The tests find out everything that a story claims in a second way.

| what was compared | how often | wrong |
|---|---|---|
| a statement used a value: which instruction had written it last, against a list of all writes | 69,903 | 0 |
| a written value is changed, 12 times each: does a statement notice that the graph does not know of? | 480 | 0 |
| only bits are changed that do not matter to a statement, as the graph says: does it notice? | 2,300 | 0 |
| the store that last changed a pixel or a variable, against a list of all stores | 9,262 | 0 |
| the outcome of a check, against a run from power-up with the same change | 368 | 0 |
| which of the last 24 presses were needed for a pixel or a variable, against such runs | 181 | 0 |

The other way round it cannot be proved by experiment. The graph said of 987 statements that a changed value mattered to
them. 963 of them came to another result with at least one of the 12 changes. For the other 24 the 12 were not enough, as in
`if x < 1000000`.

### Where do the stories end?

A hundred random lit pixels in each of three games, `node tests/why/stories.mjs count long 100 21` and so on. All 300 stories end at a
key press.

| | `nudge` | `over` | `long` |
|---|---|---|---|
| without this press the pixel would be different | 98 | 90 | 97 |
| it would be the same | 2 | 10 | 3 |
| steps of the main line, median and most | 3, 7 | 3, 5 | 3, 6 |
| checks of the steps before the end: confirmed, not needed | 148, 40 | 112, 61 | 145, 53 |
| pixels of the screen that are different without a press that was needed, median | 1,393 | 2,772 | 2,481 |

In `over` the player loses after 39 seconds and begins a second game. Most of the 10 are pixels of the frame and of the words
beside it. The new game paints them again, but without the second press of the start key they would still be there from the
first game. The check says so.

### How long does it take, and how much memory?

Milliseconds, for 60 random questions about the last 30 seconds of a game. For the first answer the history was new each time, so
that nothing had been worked out before.

| | on the clock: median, 9 of 10, worst | work: median, 9 of 10, worst |
|---|---|---|
| first answer, `over` | 279, 666, 2,029 | 78, 181, 581 |
| first answer, `long` | 319, 612, 1,800 | 93, 186, 515 |
| first answer after ten minutes of play (40 questions) | 691, 1,226, 1,580 | 206, 374, 484 |
| second answer about the same moment, `over` | 163, 331, 1,035 | 44, 84, 230 |
| check of a key press, `over` | 2, 31, 103 | 2, 10, 18 |
| check of another step, `over` | 20, 68, 191 | 5, 19, 56 |
| the screen by cause, all 183 presses of `over` | 1,558, 1,863, 1,870 | 446, 479, 526 |
| the screen by cause, all 139 presses of `long` | 1,563, 1,715, 2,490 | 407, 438, 635 |

To keep the history costs little. The 57 seconds of `long` take engine E 5.99 milliseconds of work alone and 6.08 with a history
(median of 300). Ten minutes of play with 2,992 key changes take 4.6 MB, and 6.0 MB together with the records of what was
written in every second.

Answers need more. What has been traced for them is kept, up to a million instructions. That is a minute of this game, and
about 100 MB. After a hundred questions about ten minutes of play it was between 120 and 175 MB with everything else.

## Ten stories

`node tests/why/stories.mjs read long 10 7` printed these. The pixels and moments are random, and none was left out. In brackets
stands what the check of each step says.

Some are better than others. The weakest sentences are those about loops, as in numbers 1, 3, 7, 8 and 10. The program paints a
word line by line and brings the board down two columns at a time, and there is no better reason for the place of such a pixel
than that it was its turn. Number 2 has two branches in which nothing was needed, not even the key: the piece had been over this
pixel already, or would have been. And the answer of number 6 disappoints, but it is true: the title had painted the same pixel
in the same colour before the game began.

### 1. pixel 80, 51, 52.0 seconds after the power came on

Why is this pixel teal? Because you pressed the start key 50 seconds ago.

1. This pixel was painted teal 50 seconds ago, by `paint_panel` (paints the edge of the frame and what stands beside it). [confirmed]
2. It was painted at that moment because you pressed the start key 50 seconds ago. [confirmed]

Why in this row?

- It was painted in this row because the loop `for y in 0..ROWS * SIDE` had come to 51. [nothing to test]

### 2. pixel 72, 28, 49.6 seconds after the power came on

Why is this pixel white? Because you pressed the right key 0.2 seconds ago.

1. This pixel was painted white just now, by `paint_piece` (paints the falling piece). [confirmed]
2. It was painted in this column because `column` had gone from 3 to 8 in 5 steps (one square to the right), the last one 0.2 seconds earlier. [confirmed]
3. The last of these steps came because you pressed the right key 0.2 seconds ago. [confirmed]

Why in this row?

- It was painted in this row because `row` had gone from 0 to 3 in 3 steps (one square down). [not needed]
- The last of these steps came because `hurry` had changed from 0 to 1 (the down key makes the piece fall faster). [not needed]
- `hurry` changed at that moment because you pressed the down key just now. [not needed]

Why this colour?

- It was painted white because `kind` had changed from 2 to 6 (the next piece came in at the top), 1.6 seconds earlier. [not needed]
- `kind` changed at that moment because the answer of `fits(6, 14, 0)` (is there room for the falling piece at this place?) was no. [not needed]
- The answer was this because the clock ticked: at every tick, 64 times a second, the program looks whether to do this. [nothing to test]

### 3. pixel 88, 124, 16.2 seconds after the power came on

Why is this pixel teal? Because you pressed the start key 14 seconds ago.

1. This pixel was painted teal 14 seconds ago, by `paint_panel` (paints the edge of the frame and what stands beside it). [confirmed]
2. It was painted at that moment because you pressed the start key 14 seconds ago. [confirmed]

Why in this column?

- It was painted in this column because the loop `for i in 0..LETTERS` (letters in every word) had come to 0. [nothing to test]

Why in this row?

- It was painted in this row because the loop `for i in 0..TALL` (lines of a picture) had come to 4. [nothing to test]

Why this colour?

- It was painted teal because the program says so: `paint_word(PANEL, y, word, TEAL)`. [nothing to test]

### 4. pixel 60, 136, 30.8 seconds after the power came on

Why is this pixel white? Because you pressed the drop key 25 seconds ago.

1. This pixel was painted white 25 seconds ago, by `paint_piece` (paints the falling piece). It was painted in the same colour 2 more times after that. That changed nothing. [not needed]
2. It was painted in this row because `row` had gone from 2 to 16 in 14 steps (one square down). [not needed]
3. The last of these steps came because you pressed the drop key 25 seconds ago. [confirmed]

Why in this column?

- It was painted in this column because `column` had gone from 3 to 7 in 4 steps (one square to the right), the last one 0.8 seconds earlier. [not needed]
- Before that, `column` had changed from 2 to 3 (every new piece begins in the middle), 0.4 seconds earlier. [not needed]
- `column` changed at that moment because you pressed the drop key 26 seconds ago. [confirmed]

Why this colour?

- It was painted white because `kind` had changed from 4 to 6 (the next piece came in at the top), 1.5 seconds earlier. [confirmed]
- `kind` changed at that moment because you pressed the drop key 26 seconds ago. [confirmed]

### 5. pixel 58, 136, 27.5 seconds after the power came on

Why is this pixel white? Because you pressed the drop key 21 seconds ago.

1. This pixel was painted white 21 seconds ago, by `paint_piece` (paints the falling piece). It was painted in the same colour 2 more times after that. That changed nothing. [not needed]
2. It was painted in this row because `row` had gone from 2 to 16 in 14 steps (one square down). [not needed]
3. The last of these steps came because you pressed the drop key 21 seconds ago. [confirmed]

Why in this column?

- It was painted in this column because `column` had gone from 3 to 7 in 4 steps (one square to the right), the last one 0.8 seconds earlier. [not needed]
- Before that, `column` had changed from 2 to 3 (every new piece begins in the middle), 0.4 seconds earlier. [not needed]
- `column` changed at that moment because you pressed the drop key 23 seconds ago. [confirmed]

Why this colour?

- It was painted white because `kind` had changed from 4 to 6 (the next piece came in at the top), 1.5 seconds earlier. [confirmed]
- `kind` changed at that moment because you pressed the drop key 23 seconds ago. [confirmed]

### 6. pixel 20, 142, 10.4 seconds after the power came on

Why is this pixel teal? The start key that you pressed 8.3 seconds ago led to this. But without it this pixel would be teal now too.

1. This pixel was painted teal 6.8 seconds ago, by `paint_piece` (paints the falling piece). [confirmed]
2. It was painted teal because `kind` had changed from 0 to 5 (the next piece came in at the top), 1.4 seconds earlier. [not needed]
3. `kind` changed at that moment because you pressed the start key 8.3 seconds ago. [not needed]

Why in this column?

- It was painted in this column because `column` had gone from 3 to 0 in 3 steps (one square to the left), the last one 0.9 seconds earlier. [not needed]
- Before that, `column` had changed from 0 to 3 (every new piece begins in the middle), 0.2 seconds earlier. [not needed]
- `column` changed at that moment because you pressed the start key 8.3 seconds ago. [not needed]

Why in this row?

- It was painted in this row because `row` had gone from 0 to 16 in 16 steps (one square down). [not needed]
- Before that, `row` (the top row of the 4 by 4 field of the falling piece) had been 0 since the start. [nothing to test]

### 7. pixel 4, 134, 52.3 seconds after the power came on

Why is this pixel amber? Because you pressed the drop key 28 seconds ago.

1. This pixel was painted amber 27 seconds ago, by `paint_column` (paints a column of the frame again). [confirmed]
2. It was painted at that moment because you pressed the drop key 28 seconds ago. [confirmed]

Why in this column?

- It was painted in this column because the loop `for i in 0..COLS / 2` (two columns at a time) had come to 4. [nothing to test]

Why in this row?

- It was painted in this row because the loop `for i in 0..TALL` (lines of a picture) had come to 6. [nothing to test]

Why this colour?

- It was painted amber because the 2 in `board[160]` had come from `board[120]` (a row below was full), 0.3 seconds earlier. [confirmed]
- Before that, `board[120]` had changed from 0 to 2 (the piece settled here), 9.3 seconds earlier. [confirmed]
- `board[120]` got this value because `kind` had changed from 4 to 1 (the next piece came in at the top), 1.2 seconds earlier. [confirmed]
- `kind` changed at that moment because you pressed the drop key 38 seconds ago. [confirmed]

### 8. pixel 14, 138, 50.9 seconds after the power came on

Why is this pixel amber? Because you pressed the drop key 26 seconds ago.

1. This pixel was painted amber 26 seconds ago, by `paint_column` (paints a column of the frame again). [confirmed]
2. It was painted at that moment because you pressed the drop key 26 seconds ago. [confirmed]

Why in this column?

- It was painted in this column because the loop `for i in 0..COLS / 2` (two columns at a time) had come to 3. [nothing to test]

Why in this row?

- It was painted in this row because the loop `for i in 0..TALL` (lines of a picture) had come to 2. [nothing to test]

Why this colour?

- It was painted amber because the 2 in `board[171]` had come from `board[131]` (a row below was full), 0.3 seconds earlier. [confirmed]
- Before that, `board[131]` had changed from 0 to 2 (the piece settled here), 16 seconds earlier. [confirmed]
- `board[131]` got this value because `kind` had changed from 2 to 1 (the next piece came in at the top), 1.6 seconds earlier. [confirmed]
- `kind` changed at that moment because you pressed the drop key 44 seconds ago. [confirmed]

### 9. pixel 16, 19, 18.0 seconds after the power came on

Why is this pixel teal? Because you pressed the left key 0.2 seconds ago.

1. This pixel was painted teal 0.02 seconds ago, by `paint_piece` (paints the falling piece). [confirmed]
2. It was painted in this column because `column` had gone from 3 to 1 in 2 steps (one square to the left), the last one 0.2 seconds earlier. [confirmed]
3. The last of these steps came because you pressed the left key 0.2 seconds ago. [confirmed]

Why in this row?

- It was painted in this row because `row` had gone from 0 to 1 (one square down). [confirmed]
- Before that, `row` had changed from 8 to 0 (every new piece begins at the top), 0.7 seconds earlier. [confirmed]
- `row` changed at that moment because the answer of `fits(-1, 9, 1)` (is there room for the falling piece at this place?) was no. [confirmed]
- The answer was this because the clock ticked: at every tick, 64 times a second, the program looks whether to do this. [nothing to test]

Why this colour?

- It was painted teal because `kind` had changed from 6 to 3 (the next piece came in at the top), 0.7 seconds earlier. [confirmed]
- `kind` got this value because `next_kind` had changed from 6 to 3 (a new one out of the bag), 1.8 seconds earlier. [confirmed]
- `next_kind` changed at that moment because you pressed the drop key 2.6 seconds ago. [confirmed]

### 10. pixel 100, 54, 6.7 seconds after the power came on

Why is this pixel teal? Because you pressed the start key 4.6 seconds ago.

1. This pixel was painted teal 4.6 seconds ago, by `paint_panel` (paints the edge of the frame and what stands beside it). [confirmed]
2. It was painted at that moment because you pressed the start key 4.6 seconds ago. [confirmed]

Why in this column?

- It was painted in this column because the loop `for i in 0..LETTERS` (letters in every word) had come to 1. [nothing to test]

Why in this row?

- It was painted in this row because the loop `for i in 0..TALL` (lines of a picture) had come to 6. [nothing to test]

Why this colour?

- It was painted teal because the program says so: `paint_word(PANEL, y, word, TEAL)`. [nothing to test]

## Tests

    node --test tests/why/history.test.mjs       runs again, changed runs, the record of what was written
    node --test tests/why/graph.test.mjs         who used what, against a second way to find it, and by experiment
    node --test tests/why/values.test.mjs        the calculations against what the machine stored
    node --test tests/why/why.test.mjs           the stories and their checks, against runs from power-up
    node --test tests/why/causemap.test.mjs      the screen by cause, against its definition
    node --test tests/why/                       these and the tests of the gates and of the two worlds

    node tests/why/stories.mjs read long 10 7    ten random stories of a recorded game, with their checks
    node tests/why/stories.mjs count long 100 7  how the checks of a hundred stories come out
    node tests/why/stories.mjs speed long 100 7  how long they take
    node --expose-gc tests/why/stories.mjs size long 10     how much memory the history of ten minutes needs
