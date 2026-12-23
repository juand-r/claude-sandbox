# Machine architecture (v3.1, 2026-12-23 01:30 UTC)

v2 (U-shaped bus, one clock loop per unit) is superseded; the reasons are in "Why v3" below.

Model run by the machine: N binary units, x_i(t+1) = [ sum_j W_ij x_j(t) >= theta_i ],
W_ij in {-1,0,+1}, exactly F = 2^k nonzeros per row (F = 64, k = 6). Units 0..4 are the character bits.

## Time
Everything is a glider. Slot length P = 115 ticks. A frame has S' = 2N + g slots, g = 7 guard slots
(always empty), so a frame lasts H = S'P ticks (N = 64: S' = 135, H = 15,525). A cycle is two frames,
A then B; frame B carries the complement of frame A. Constraints that fix these numbers:
* every glider loop built from a splitter and 4 Snarks has period = 5 (mod 8), and the ROM and source
  loops have period H, so S'P = 5 (mod 8);
* the latch emits its second output (O2) 115 ticks after the first (P) on a lane 8 apart, so with
  P = 115 the two outputs write adjacent bus slots using the same annihilation geometry;
* the splitter needs >= 78 ticks between gliders.

## Bus: two passes in the same direction (S shape)
* A source loop emits a full stream (a glider in every data slot) onto the WRITE leg.
* The write leg passes every unit; unit i deletes the bus glider in slot X_i or Y_i with one of its
  latch outputs (perpendicular annihilation). After the write leg, frame A has X_i = x_i,
  Y_i = not x_i; frame B has the complements.
* The bus turns 180 degrees (2 Snarks), runs back along a RETURN path, turns 180 degrees again and
  runs along the READ leg, in the same direction as the write leg, past every unit. Each unit taps
  the read leg with a splitter and receives a full copy.
* A CLOCK line, parallel to the read leg and tapped by the same kind of splitter, carries one glider
  per frame. Each unit's tap sends it to the latch's read input.

Per unit the read leg and the clock line pass one splitter (tau shift 37, lane +22). The write leg
passes a "hairpin": a splitter whose back output is turned SE and then NE to continue the bus
(forward output eaten). Its tau shift is 267 = 37 + 2P (verified with a 6-glider stream). Unit
bodies are translates by T_BODY = (U + 11, -U + 11), U = 200; hairpins by T_WRITE = (U + 42, -U + 42),
because the hairpin moves the bus 42 steps SE where the read splitter moves it 11. The latch outputs
travel SE through empty space from the body to the write leg, 31 steps further for each unit. With
these numbers unit i writes slots X_i = 2N-2-2i and Y_i = 2N-1-2i (derivation in NOTES.md). All
units are identical up to ROM contents and counter presets.

Splitters and Snarks preserve lane parity, so the write leg is on an even lane like the read leg
(lane 0 at unit 0). Unit 0's write lane is 3980 (v = 1990, just SE of the ROM loops).

## Unit
* Read tap -> Snark (SW to SE) -> AND crossing with the ROM stream -> counter input.
* ROM loop (period H): a glider at every data slot the unit does NOT use. Its splitter's back output
  crosses the bus copy; coincident gliders annihilate, so only the selected slots reach the counter.
  For W_ij = +1 the unit selects X_j, for W_ij = -1 it selects Y_j.
* Counter: 6 CC semi-Snarks in a ripple chain, preset to V0 = 64 - T_i, T_i = theta_i + #(-1 in row i).
  It gets exactly 64 gliders per cycle, so it overflows exactly once per cycle and returns to V0.
  It overflows in frame A iff the unit fires. Overflow = trigger + 156 ticks (tau).
* Latch: Callahan's bistable switch. Overflow sets it; the clock glider reads it at the end of each
  frame. Home: the read glider passes (output P). Set: it resets and emits O2 (115 ticks later, lane
  +8). So P carries [not x after frame A, x after frame B] and writes X_i; O2 carries the opposite
  and writes Y_i. A read must come >= 116 ticks after a set and >= 4 ticks before the next set; the
  guard slots give a window of (g+1)P - 120 = 800 ticks.

## Global parts
* Bus source: a loop of period H holding 2N gliders; its splitter's back output is the write leg.
  It sits SE of the write leg, just SW of unit 0's crossing.
* Clock source: a mirrored loop of period H holding one glider, body NW of the clock line, SW of
  unit 0's clock tap.
* Return path: after the last hairpin, 4 Snarks: NE -> NW (just past the last unit), NW leg up to
  v_ret (NW of the clock source), NW -> SW, SW leg back past all units, SW -> SE (SW of the clock
  source), SE leg, SE -> NE onto lane 0 into unit 0's read tap. Eaters end the read leg and the clock
  line after the last unit.
* Timing: with D_wr the tau shift from unit 0's write lane to unit 0's read lane and CLK the clock
  offset, unit 0's outputs from frame f meet frame f + L when
  D_wr + CLK = L H + (2N-2) P - 245 - tb   (245: copy-lane delay; tb: write-crossing timing).
  The compiler picks the smallest even L that fits, lengthens the NW leg (8 ticks per step) and
  takes CLK inside the measured read window. N = 64: L = 12, 6 interleaved computations.

## Start-up (no special hardware)
The machine starts with every counter at its preset, every latch home, the ROM and source loops
full, and the first L frames (the boot frames) already on the bus. The clock line holds gliders only
from frame 0 on, so a unit does nothing until frame 0 reaches it. The bus carries m = L/2
interleaved, independent copies of the computation; computation c is started by boot frames 2c
(state x) and 2c+1 (its complement).

The initial pattern is built by an assembly simulation: start from the static parts and inject
gliders one at a time (ROM fills, boot frames as if emitted by the bus source, the bus source's own
gliders timed so its first emission is frame L, the clock glider for frame 0). The state after the
last injection is the machine (src/compiler.py).

## Why v3
* U-shaped bus (v2): the read-to-write delay of unit i grows with its distance from the turn, by
  more than a cycle across the machine, so units would write into different cycles and the network
  would stop being synchronous. Parallel write and read legs give every unit the same delay.
* A clock loop per unit (v2) runs from t = 0 and would overwrite the pre-written start frames; a
  shared clock line starts each unit exactly when frame 0 arrives.
* With one splitter on the read leg and only Snarks on the write leg, the per-unit delay difference
  is 3 mod 8, which can never equal 2P; the write-leg hairpin (splitter back output) fixes the
  residue.
