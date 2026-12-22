# Machine architecture (v2, 2026-12-22 23:40 UTC)

Model run by the machine: N binary units, x_i(t+1) = [ sum_j W_ij x_j(t) >= theta_i ],
W_ij in {-1,0,+1}, exactly F = 2^k nonzeros per row. Units 0..4 are the character bits.

## Signals
Everything is a glider. Time is divided into cycles of length C (one cycle = one character).
A cycle has two frames, A and B, each of S' = 2N + g slots of P ticks (g guard slots, always empty).

## Bus (U shape)
* A source loop emits a full stream (a glider in every non-guard slot) onto the WRITE leg.
* Each unit owns two slots, X_i and Y_i, and writes them by deleting the bus glider (head-on
  annihilation with one of its output gliders). After the write leg the bus carries, in frame A,
  X_i = x_i and Y_i = not x_i, and in frame B the complements.
* The bus turns 180 degrees (two Snarks) and runs back along the READ leg, where every unit has a
  splitter tap that sends it a full copy of the bus.

## Unit
* ROM loop (period C/2): holds a glider at every slot the unit does NOT use. Its splitter sends the
  ROM stream across the unit's bus copy; coincident gliders annihilate, so only the selected slots
  survive: for w_ij = +1 the unit selects X_j, for w_ij = -1 it selects Y_j.
* Counter: k CC semi-Snarks in a ripple chain, preset to V0. Per cycle it receives exactly F gliders
  (each selected input gives one glider in frame A or in frame B), so it overflows exactly once per
  cycle and returns to V0. It overflows in frame A iff (count in A) >= 2^k - V0, i.e. iff the unit fires.
  Measured: overflow trajectory = trigger input + fixed delay (156 ticks in tau for k=6).
* Latch: Callahan's bistable switch (boat/block). The overflow glider sets it (boat -> block).
  A read glider at the end of each frame either passes (latch home) or resets it and emits a glider
  on a second lane. So the pass lane carries [not x at mid-cycle, x at end] and the second lane
  [x at mid, not x at end]; they write X_i and Y_i on the write leg.
  Measured: the read must come >= 116 ticks after a set and >= 4 ticks before the next set.
* Clock: a small loop + splitter + semi-Snark divider per unit gives the two read gliders per cycle;
  its phase is set per unit by the initial glider position.

## Why this shape
* Reading the bus is destructive, so every unit gets its own copy (one splitter per unit).
* All writes must precede all reads of the same frame, hence the U.
* The complement trick (frame B = inverted frame A) makes the counter reset itself.
* The second latch output supplies not-x in frame A, so negative weights need no extra hardware.
