# life-lm: a language model that runs in Conway's Game of Life

Goal (24 h, started 2026-12-22 21:39 UTC): a Life pattern that, when run, writes English text
(TinyStories-style story openings) one character per machine cycle. The computation is a binary
recurrent threshold network; every multiply-add happens in glider collisions.

## Architecture (v1, decided 22:50 UTC)

Model: N_u = 128 binary units (hidden + 5 char bits in two sign copies).
  x_i(t+1) = [ sum_j W_ij x_j(t) >= theta_i ],  W_ij in {0, s_j} with s_j = +1 (excitatory) or -1 (inhibitory)
  (Dale's law), exactly F nonzero weights per row (fixed fan-in), integer thresholds.
  The char-bit units hold the emitted character; greedy decoding = no randomness.

Hardware: everything is gliders on fixed time slots of period P.
  * Bus: a full clock stream (one glider per slot). 128 slots per half-cycle, two halves per cycle.
  * Merge (wired NOR): each unit's latch output deletes its slot's bus glider (2-glider annihilation).
  * Broadcast: the bus passes one splitter per unit; the copy goes to the unit.
  * Weights: each unit has a glider loop (ROM) of period C/2 holding F gliders at its input slots;
    the ROM stream crosses the unit's bus copy and deletes the slots the unit ignores... (see NOTES)
  * Counting: survivors enter a ripple counter of semi-Snarks (one carry per 2 gliders), preset to V0.
    Complement trick: each cycle has two halves; in the second half every input arrives inverted, so
    exactly M = F gliders arrive per cycle and the counter returns to V0 by itself. The top carry
    falls in the first half iff the unit fires.
  * Latch: a block pushed by the carry; read at mid-cycle and end of cycle by a clock glider that
    passes iff the block is home. Output: not-x at mid, x at end (Manchester code) = the bus format.

## Steps
1. [ ] Components: Snark, semi-Snark chain, splitter (multiples of P), block latch, annihilation, eater.
2. [ ] Train model under hardware constraints; exact integer reference implementation.
3. [ ] Compiler: placement + exact timing; snapshot construction of the initial state.
4. [ ] Simulator (own sparse engine) + cross-check with bgolly.
5. [ ] Full run, bit-exact comparison with the reference model.
6. [ ] Viewer page, video, report (PDF).
