# Plan: a language model inside Conway's Game of Life

**Status: stopped on 2026-12-22, about 17:20, at the user's request.** Only the Life
engine (`sim/`) was finished and tested. No circuit was built and no network was
trained; everything below is a design, not a result.

Started 2026-12-22 17:00 (Austin).

## Goal

One Life pattern, run under the ordinary rule B3/S23 and nothing else, that
contains a trained neural network and writes English text. It must open in stock
Golly, and its output must agree symbol for symbol with a reference
implementation of the same network.

## Why it might matter

Dennett ("Real Patterns", 1991) asked us to imagine a Life pattern that plays
chess, and argued that predicting it by its goals would be vastly cheaper than
predicting it cell by cell. Building a Life pattern that writes lets us measure
that: the cost of predicting the next letter at the level of cells, of gliders,
of neurons, and of a reader who knows the text.

## Prior art (searched 2026-12-22)

Found: logic gates and computers in Life (Rendell, Loizeau, Carlini), a verified
"Life in Life" (Myreen and Carneiro 2025), many networks trained to imitate Life.
Not found: any trained network, or any language model, running inside Life.
Absence of evidence only; say so in the report.

## Machine

Signals are gliders in time slots 60 generations apart. Glider present = 1.

A synchronous network of threshold units (McCulloch and Pitts 1943):

    x_i(t+1) = sign( sum_s w_is u_s(t) + b_i ),   w in {-1,+1}, x in {-1,+1}

- A bus carries the state serially past every neuron, one bit per slot. Each
  window of L slots is followed by a window with the complement of the same bits.
- Each neuron keeps its L weights as gliders going round a closed loop of Snark
  reflectors. The loop length equals the window, so weight s meets bit s.
- Two gliders that meet head-on at a crossing annihilate; one alone passes. That
  is XOR, which for +-1 numbers is multiplication.
- Survivors go to a chain of semi-Snarks (each passes every second glider): a
  binary counter. Its starting value is the bias. Overflow = threshold reached.
- Over the window and its complement every neuron receives exactly L pulses, so
  with L a multiple of the counter's modulus the counter resets itself.
- Overflow sets a one-bit latch. A probe glider at the end of the window reads
  and clears it, and the answer joins the return bus in the neuron's own slot.
- The latch gives the answer in the first window and its complement in the
  second, so the return bus already has the form the next step needs.

## Steps

- [x] Exact dense Life engine, checked against Golly
- [ ] Train networks under the hardware constraints (background)
- [ ] Fast parallel simulator for the whole machine (background)
- [ ] Reactions: annihilation, kickback tap, crossing, in period-30 streams
- [ ] Neuron module in Life; test against the arithmetic on random inputs
- [ ] Ring of neurons; test on random networks
- [ ] Output stage: letters written in the plane
- [ ] Full machine with trained weights; long run; compare with the reference
- [ ] Independent check in Golly
- [ ] Report (PDF), interactive page

## Rules for this project

- Nothing is claimed until a simulation in Life has shown it.
- Every circuit is checked against the arithmetic it is meant to compute.
