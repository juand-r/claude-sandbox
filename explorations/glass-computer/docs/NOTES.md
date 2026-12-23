# Notes

Newest at the bottom. Times are UTC, 23 December 2026 unless noted.

## 02:30 The zoom is not new, so the weight moves to causes

The prior-work search (`docs/prior_work.md`) found that two projects from the last
three months already zoom without a cut from a running game down to a transistor,
and one of them also slows time as you go in. We were wrong to guess that nobody had
joined the levels. Decision:

- keep the zoom, because the rest needs it, but never present it as new;
- put the main effort into what 191 searches did not find: an answer that runs from
  a lit pixel back over many instructions to a key press, through source line,
  instruction, gates and transistors, with every step tested by running the machine
  again without it;
- add two things that follow from the same engines: the whole screen coloured by the
  responsible key press, and two worlds (with and without one key press) drawn on
  the same chip at every level;
- keep the second thing that was not found: a whole computer whose transistors are
  taken from its drawn layout and then run its own compiled game.

Wording rule for the page and the report: "we did not find it in 191 searches",
never "new" or "first".

## Things learned while building

- A cross-coupled pair (flip-flop, latch) that starts with both sides equal makes a
  solver that updates all nodes at once oscillate for ever. Simulators must start
  from a legal state and update one event at a time.
