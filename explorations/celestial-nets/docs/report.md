---
title: "Orrery: neural networks made of celestial mechanics"
subtitle: "Image classifiers, image generators and language models whose computation is Newtonian gravity"
date: "December 2026 (24-hour autonomous exploration)"
---

<!-- DRAFT. Lines marked TODO are filled in as runs finish. Every number in this file comes
from a results/<run>/final.json or analysis.json file named in the Appendix. -->

# Summary

I built a small library of differentiable gravitational dynamics and used it to make the
three kinds of models the request named: image classifiers, image generators and language
models. Each kind exists at up to three levels of physical purity, from a literal simulation
of point masses to gravity used as one module inside a standard network (Section 2). The
main findings:

1. **A literal Newtonian system reads handwritten digits.** The ink of an MNIST digit is a
   fixed mass distribution. Sixty-four massless probes, launched from trained positions and
   velocities, fall through its gravity for 30 leapfrog steps, and one linear map of their
   final positions and velocities gives the class. It scores 97.12% on the 10,000 test
   images with 4,235 learned numbers. That is better than logistic regression on the pixels
   (92.24%), level with a one-hidden-layer network that has 19 times as many parameters
   (97.04%), and worse than a small convolutional network with half as many (97.84%).
   Dividing the time step by four changes the answer for one test image in 10,000, and the
   probes conserve energy to about one part in a thousand, so the classifier computes with
   the continuous Newtonian flow and not with integration error (Section 4).
2. **The same physics draws digits.** In a flow-matching generator, the estimate of the
   clean image is a photograph of stars that fell through the gravity of the noisy image.
   Everything learned is a launch condition, a mass-to-light ratio or a camera setting.
   TODO: main-run numbers (Section 5).
3. **Gravity can replace attention, at a cost.** In a character-level language model on
   TinyShakespeare, gravitational token mixing reaches 1.740 nats per character against
   1.566 for softmax attention at equal training budget, and the gap grows with the amount
   of history a prediction can use. A language model made only of gravitating bodies, with
   7,209 learned numbers, reaches 2.101. With its bodies held still it falls back to the
   bigram level (2.480), so gravity does carry information between characters. Almost all
   of it comes from the eight characters before the current one. TODO: Level 1 language model (Section 6).
4. **Celestial mechanics brings tools as well as forces.** The leapfrog integrator can be
   run backwards, so backpropagation can recompute activations instead of storing them;
   particle-mesh gravity mixes $N$ bodies in time close to linear in $N$; and Lyapunov
   exponents measure how chaotic a trained model is (Sections 3 and 4.4).

An interactive page (`web/index.html`) runs the trained digit reader and the digit generator
in the browser, with the orbits drawn in 3-D. The page's computations were checked against
PyTorch (Section 4.2 and 5.2).

All experiments ran on 4 CPU cores in about one day, so the models are small. The
comparisons are made at equal size or equal training budget, and they say what the
gravitational models do and do not do well at this scale. They say nothing about large
scale.

# 1. The question

Can the computations of celestial mechanics do the work of a neural network? I mean this
literally. The forward pass should be the motion of gravitating bodies. Learning should
change masses and initial conditions. The answer should be read off from where the bodies
end up.

The question has a technical motivation. The acceleration of a body in a cluster is a
weighted sum over all other bodies,
$$ a_i = G \sum_j m_j \frac{x_j - x_i}{(|x_i - x_j|^2 + \epsilon^2)^{3/2}}, $$
where $\epsilon$ is the Plummer softening length used in every N-body code. This is an
$N \times N$ matrix of weights applied to $N$ vectors, which is the shape of attention in a
transformer. A leapfrog integrator applies such updates step after step, which is the
shape of a residual network. Celestial mechanics also brings tools that machine learning
has use for: symplectic integrators that are exactly reversible, the restricted N-body
problem (bodies that feel gravity without exerting it), fast solvers for the field of many
masses, and a theory of chaos.

The work has three parts.

1. A library, `orrery/`, of differentiable gravitational dynamics (softened forces,
   leapfrog integration, potentials and energies, a particle-mesh solver), tested against
   the physics it claims to implement.
2. Three levels of models, from a literal N-body simulation to gravity used as a module
   inside an otherwise standard network. The levels are kept apart so that no claim about
   one is mistaken for a claim about another.
3. For each kind of model the request asked for, at least one working instance, with
   baselines and controls.

# 2. Three levels of purity

**Level 0: Newtonian.** Only point masses in three-dimensional space and Newton's law of
gravitation, softened. The trainable quantities are physical: masses, initial positions
and initial velocities. The input enters as masses or initial conditions. The output is a
measurement of the final state, followed by at most one linear map; one variant has a fully
physical read-out. A Level 0 model is a simulation that could in principle be built out of
real masses, with the caveats of Section 9.

**Level 1: Hamiltonian.** Bodies live in a learned $d$-dimensional space. Every force is the
gradient of a potential: gravity between bodies, measured in several learned
three-dimensional projections ("heads"), and the fields of fixed self-gravitating sheets.
Each layer is one kick and one drift of the leapfrog method. There is no LayerNorm and no
other non-physical operation inside the dynamics. Input and output maps are linear.

**Level 2: Engineered.** Gravity replaces softmax attention as the token-mixing module of a
standard transformer, with LayerNorm and an MLP around it. This is the head-to-head test of
gravity against attention as a component.

Table 1 lists the models built at each level.

| | image classifier | image generator | language model |
|---|---|---|---|
| Level 0 | probes falling through the digit (4.1) | photograph of falling stars (5.2) | constellations of characters (6.4) |
| Level 1 | | Hamiltonian flow network (5.3) | Hamiltonian language model (6.3) |
| Level 2 | gravity vision transformer (4.6) | gravity flow transformer (5.3) | gravity transformer (6.2) |

Table: The models, by level and kind; section numbers in parentheses.

**A recipe.** Every model in this report was designed by answering the same five questions.

1. Where does the input go? Either into masses (the brightness of a pixel, or of a noisy
   pixel, becomes mass) or into initial conditions (a character launches its constellation).
2. What is trained? Physical quantities: launch positions and velocities, masses, and
   conversion factors such as a mass-to-light ratio.
3. Who feels whom? All bodies feel all others (N-body), test particles feel fixed masses
   (restricted), or later bodies feel earlier ones (causal).
4. What is measured? Final positions and velocities, a photograph, or the height a body
   reaches.
5. Is it still physics? Halve or quarter the time step and check that the answers do not
   change, and check that energy is conserved where it should be.

Training is backpropagation through the leapfrog integrator. In code, a complete Level 0
classifier is a few lines (given a batch of images `x` and labels `y`, this runs as written
from the project directory):

```python
import torch
import torch.nn.functional as F
from orrery import gravity as gr
from orrery.newtonian import pixel_sites

H = 64
sites = pixel_sites(28)                    # pixel centres on the plane z = 0
lo, hi = torch.tensor([-14., -14., -3.]), torch.tensor([14., 14., 3.])
q0 = torch.nn.Parameter(lo + (hi - lo) * torch.rand(H, 3))   # launch positions
v0 = torch.nn.Parameter(0.1 * torch.randn(H, 3))             # launch velocities
readout = torch.nn.Linear(6 * H, 10)

def classify(images):                      # (B, 28, 28), brightness in [0, 1]
    m = images.flatten(1)                  # brightness is mass
    accel = lambda q: gr.cross_accel(q, sites, m, G=1.0, eps=1.0)
    B = len(m)
    q, v = gr.leapfrog(q0.expand(B, -1, -1), v0.expand(B, -1, -1), accel,
                       dt=0.1, n_steps=30)
    return readout(torch.cat([q, v], -1).flatten(1))

loss = F.cross_entropy(classify(x), y)
loss.backward()             # gradients reach q0 and v0 through the orbits
```

# 3. Building blocks

Table 2 lists the computations of celestial mechanics used in this work and the job each one
does in a network.

| computation from celestial mechanics | role in a network | where |
|:--------------------------------|:--------------------------------|:-----------|
| acceleration of a body in a cluster | token mixing, in place of attention | 3.1, 6.2, 6.4 |
| restricted problem (test particles) | separate queries and keys; causal masking | 3.1, 6.4 |
| field of a fixed mass distribution | nonlinear reading of an input image | 4.1, 5.2 |
| field of isothermal sheets | the MLP of a Hamiltonian network | 3.3 |
| gravity in more dimensions (Gauss's law) | value vectors; a more selective kernel | 3.1 |
| leapfrog integration | depth: one step per layer | 3.2 |
| time reversal of the leapfrog | backpropagation without stored activations | 3.4 |
| particle-mesh solver | mixing of $N$ bodies in close to linear time | 3.5 |
| energy conservation, smaller time steps | tests that a model computes with physics | 4.3 |
| Lyapunov exponents | how chaotic a trained model is | 4.4 |
| photograph of a star field | turning bodies back into an image | 5.2 |

Table: Computations of celestial mechanics and their roles; section numbers in the last column.

## 3.1 Gravitational token mixing

In a transformer each token is a vector $z_i \in \mathbb{R}^d$. Gravitational mixing (`GravMix`)
turns tokens into bodies. Each of $H$ heads is a Euclidean space, three-dimensional by
default. Head $h$ places token $i$ at a point
$x_i = P_h z_i$ and gives it a mass $m_i = \mathrm{softplus}(w_h \cdot z_i + c_h)$. The output of the
head for token $i$ is the gravitational acceleration of body $i$:
$$ a_i = G_h \sum_j w_{ij} (x_j - x_i), \qquad w_{ij} = \frac{m_j}{(|x_i - x_j|^2 + \epsilon_h^2)^{3/2}}. $$
$G_h$ and $\epsilon_h$ are learned per head. The heads' outputs are concatenated and mapped back
to $d$ dimensions by a linear layer, as in attention.

Table 3 sets this beside softmax attention.

| | softmax attention | gravitational mixing |
|---|---|---|
| weight $w_{ij}$ | $\exp(q_i \cdot k_j)$, normalised over $j$ | $m_j / (r_{ij}^2 + \epsilon^2)^{3/2}$, not normalised |
| similarity | dot product | nearness in head space |
| decay | exponential in the logit | power law, $r^{-3}$ for $r \gg \epsilon$ |
| what is summed | value vectors $v_j$ | displacements $x_j - x_i$ |
| symmetry | none | pairwise forces equal and opposite (N-body variant) |
| sign of weights | positive | positive (attraction only) |

Table: Softmax attention and gravitational mixing.

Three variants come from celestial mechanics.

- **N-body** (`nbody`): one body per token, mutual gravity as above.
- **Restricted** (`restricted`): token $i$ launches a massless test particle at $x_i = P_h z_i$
  into the field of masses at $y_j = K_h z_j$, with separate projections. This is the
  restricted N-body problem. The two projections play the roles of queries and keys.
- **Values through extra dimensions** (`d_value` $> 0$): the masses also sit at points $u_j$
  in extra dimensions, where the test particle sits at the origin. Gravity in the combined
  space has distance $r_{ij}^2 = |x_i - y_j|^2 + |u_j|^2$, and its component along the extra
  axes is $G \sum_j w_{ij} u_j$: a weighted sum of "values". Nothing here leaves Newtonian
  gravity; the values are coordinates.

**Causal masking** for language models has a celestial-mechanics reading: body $i$ feels
bodies $j < i$ but they do not feel it. Each new token is a test particle in the field of
its predecessors. This is a hierarchy of restricted problems. It breaks Newton's third law
on purpose, and the time-stepping map stays invertible and volume preserving (Section 3.2).

**Gravity in more dimensions.** In the values variant the bodies live in $D = 3 + d_v$
dimensions, but the force above still uses the three-dimensional law, $r^{-2}$. Gauss's law
in $D$ dimensions gives a force that falls as $r^{-(D-1)}$, with weight
$w_{ij} \propto m_j (1 + r_{ij}^2/\epsilon^2)^{-D/2}$ once the softening is included. For
$D = 32$ that is a far more selective kernel than the three-dimensional one, and it is still
the physics of gravity in its own space. The option `law="gauss"` uses it. A test checks that
the library's kernel gives a force falling as $r^{-(D-1)}$ at large $r$, and that in three
dimensions it reduces to the Plummer kernel.

An option divides the weights by their sum, so a body accelerates toward the local centre
of mass. That is not Newtonian, and the models that use it say so.

## 3.2 First-order and second-order networks

A standard residual network updates $z \leftarrow z + F(z)$: the change of state is proportional to
the force, which is overdamped motion. Newtonian dynamics is second order. With a position
$q$ and a velocity $v$ per token, one layer is a kick and a drift:
$$ v \leftarrow v + \Delta t\, F_l(q), \qquad q \leftarrow q + \Delta t\, v. $$
For any force that depends only on the positions, this map is invertible (undo the drift,
then the kick) and preserves volume in the space of positions and velocities, because each
half is a shear with Jacobian determinant 1. If the force is the gradient of a potential, the
map is also symplectic. A causal mask breaks the symmetry that makes the force a gradient, but
not the invertibility or the volume preservation.

This update has appeared before in machine learning. Chang et al. (2018) wrote it in two-step
form, $Y_{j+1} = 2Y_j - Y_{j-1} - h^2 K_j^\top \sigma(K_j Y_j + b_j)$, for one particular force,
and called the result a leapfrog network. With $\sigma = \tanh$, their force is the field of
self-gravitating isothermal sheets of Section 3.3 with all $c_k = 1$, so their leapfrog network
can be read as bodies falling through a stack of such sheets. The momentum residual networks
of Sander et al. (2021) update $v \leftarrow \gamma v + (1 - \gamma) f(x)$, $x \leftarrow x + v$; the
kick-drift step is the limit $\gamma \to 1$ after the rescaling $f \to f/(1-\gamma)$, which those
authors describe.

## 3.3 Level 1: Hamiltonian networks

The Level 1 models use only conservative forces inside the dynamics:

- Gravity in $H$ learned projections. The force on body $i$ in the full space is $P_h^\top a_i$:
  the head-space acceleration pulled back through the same projection that defined the head
  space. With this tie the force is exactly $-\nabla U / m_i$ for the potential
  $U = -\sum_h G_h \sum_{i<j} m_i m_j / \sqrt{|P_h (q_i - q_j)|^2 + \epsilon_h^2}$.
  An untied output map would not be a gradient.
- Isothermal sheets in place of the MLP. A self-gravitating isothermal sheet (Spitzer 1942)
  has density proportional to $\mathrm{sech}^2(\zeta / \zeta_0)$, where $\zeta$ is the distance
  from its mid-plane, and field $-2\pi G \Sigma \tanh(\zeta/\zeta_0)$ along its normal. $K$ such
  sheets exert the force $-W^\top \mathrm{diag}(c) \tanh(W q + b)$ with $c \geq 0$: a tanh MLP with
  tied weights and a convex potential, $\sum_k c_k \log\cosh(w_k \cdot q + b_k)$.
- Masses fixed per body for the whole forward pass (set once from the input embedding).

LayerNorm and the output head act only after the dynamics, as a measurement. Tests check that
each layer's force equals minus the gradient of the stated potential, divided by mass.

## 3.4 Reversible backpropagation

Because the kick-drift map is invertible, backpropagation does not need to store the
intermediate states. They can be recomputed backwards from the final state, as in
reversible residual networks (Gomez et al. 2017) and the leapfrog networks of Chang et al.
(2018). The library implements this (`orrery/reversible.py`). On a four-layer Hamiltonian
language model it gives the same loss and the same gradient norm as ordinary
backpropagation, to all ten printed digits (0.2970779240).

TODO: memory against depth from `bench_reversible` (Figure R).

In floating point the reconstruction is not exact, because each inverse step rounds
differently from the forward step it undoes, and the error can grow with depth. (Maclaurin
et al. (2015) met the same problem when reversing gradient descent and solved it by storing
the few bits that each step loses.) At initialisation and depth 4 the rebuilt input state
differs from the true one by at most $10^{-6}$ in float32, at the rounding level of numbers
of size 5. TODO: quote the reconstruction error against depth from the benchmark.

## 3.5 Particle-mesh gravity

Direct summation costs $O(N^2)$. Cosmological simulations instead deposit the masses on a
grid, solve for the field with a fast Fourier transform, and interpolate the field back to
the bodies (the particle-mesh method; Hockney and Eastwood 1981). `orrery/pm.py` implements
it differentiably: cloud-in-cell deposit, convolution with the softened force kernel on a
zero-padded grid (so the field is not periodic), and cloud-in-cell interpolation. Its cost
is $O(N + M \log M)$ for $M$ grid cells.

Against direct summation on 4,000 bodies with softening 0.5, the median relative error of
the force is 11.6% on a $16^3$ grid, 4.5% on $32^3$ and 1.7% on $64^3$. The error is set by
the grid spacing relative to the softening, as expected. A test checks the accuracy on a
$48^3$ grid and checks the gradients against finite differences.

TODO: time against $N$ from `bench_pm` (Figure P), and the crossover with direct summation.

The particle-mesh solver makes a token mixer whose cost grows almost linearly with the number
of tokens. I did not train a language model with it in this project (Section 9).

## 3.6 Software

`orrery/` is plain PyTorch. The gravitational kernels are written with ordinary tensor
operations and compiled with `torch.compile`; an early hand-written fused kernel with a
custom backward pass was slower than the compiled version on this CPU and was dropped. Batches
of images with different numbers of inked pixels are padded with zero masses, which exert no
force, so every batch has the same shape and compiles once. The test suite (41 tests) checks
the physics (forces are gradients of potentials, momentum and energy conservation,
reversibility of the leapfrog step, Kepler's third law, the field of an isothermal sheet), the
causal masks, the particle-mesh solver, the reversible backpropagation and the shapes and
gradients of every model.

# 4. Image classifiers

## 4.1 Level 0: probes falling through the digit

The image is a fixed mass distribution. Pixel $p$ sits at a site $s_p$ on the plane $z = 0$
(grid spacing 1, image centred at the origin) with mass $\Upsilon \cdot b_p$, where $b_p \in [0, 1]$
is its brightness and $\Upsilon$ is a trainable mass-to-light ratio. The pixel masses do not move.

$H$ probe bodies start at trainable positions $q_h(0)$ and velocities $v_h(0)$. In the main
model they are test particles: they feel the image's gravity but exert none. They move for
$T = 3$ time units ($30$ leapfrog steps of $\Delta t = 0.1$) with softening $\epsilon = 1$ pixel and
$G = 1$. The final positions and velocities, $6H$ numbers, are mapped to ten class scores by
one linear layer.

Figure 1 shows the trained system at work on two test images.

![The trained classifier at work. Top: the 64 probes seen from above. They start from the same trained launch points for every image (hollow circles), fall through the gravity of a 1 (left) or of a 0 (right), and land in different places (blue dots). The 0 has more ink, so more mass, and pulls the probes harder. Bottom: the same flights seen from the side; the probes swing through the plane of the digit. One linear map of the landing positions and velocities gives the class.](figures/level0_orbits.png){width=92%}

The trainable parameters are the launch conditions ($6H$ numbers), $\Upsilon$, and the read-out
($6H \times 10 + 10$). For $H = 64$ that is 4,235 numbers in all, of which 385 are physical.
Training is backpropagation through the 30 leapfrog steps (cross-entropy loss, Adam, 4 epochs,
batch 128). The launch positions start uniformly at random over the image and up to 3 units
above or below its plane, with small random velocities.

Two variants change the physics:

- Interacting probes: each probe has a trainable mass and the probes attract each other as
  well as being attracted by the image.
- Moons: ten extra bodies, one per class, interact with everything. The class score is the
  height $z$ that the class's moon reaches at the end. This read-out has one trainable
  number (the unit of height), so the whole classifier is a physical system.

Two controls separate the contribution of the motion from that of the read-out:

- Field read-out: the probes do not move. The features are the image's gravitational
  field at the launch positions (which are still trained). This field is linear in the pixel
  brightness, so the classifier is a linear model of the image, with the same probes and the
  same kind of read-out as the moving version.
- Reservoir: the probes keep their random initial launch conditions and only the read-out
  is trained.

## 4.2 Accuracy

Table 4 gives test accuracy on the 10,000 MNIST test images. All models were trained on the
first 55,000 training images; the last 5,000 served for validation.

| model | learned numbers | test accuracy |
|:----------------------------------------------|---------:|---------:|
| Newtonian computer, 64 test-particle probes | 4,235 | 97.12% |
| same, interacting probes | 4,299 | 97.08% |
| same, moons read-out (fully physical) | TODO | TODO |
| control: field read-out (no motion) | 2,123 | 91.89% |
| control: reservoir (random launch, trained read-out) | 3,850 | 93.14% |
| logistic regression on pixels | 7,850 | 92.24% |
| neural net 784-5-10 (ReLU) | 3,985 | 88.12% |
| neural net 784-100-10 (ReLU) | 79,510 | 97.04% |
| small convolutional net (two 5x5 conv layers, 4 and 8 maps) | 2,202 | 97.84% |

Table: MNIST test accuracy of the Newtonian computer, its variants and controls, and pixel baselines.

The Newtonian computer is far better than logistic regression on the pixels and as good as a
one-hidden-layer network with nineteen times as many parameters. (The 0.08-point difference
from that network is 8 test images. TODO: compare with the spread between two seeds.) It is
worse than a small convolutional network with half as many parameters. The comparison with
the convolutional network is the one to keep in mind: gravity is a workable computing medium
here, not a better one.

The read-out holds 3,850 of the 4,235 learned numbers, so one could suspect that it does the
work. The field control answers this. It keeps the probes, their trained launch positions and
a linear read-out, but the probes do not move: the read-out sees the gravitational field of
the image at the launch points. It reaches 91.89%, slightly below logistic regression on all
784 pixels (92.24%). Letting the probes fly for three time units, with nothing else changed,
raises the accuracy to 97.12%.

The moving version also measures velocities, so its read-out sees $6H$ numbers instead of
$3H$. That is not what makes the difference. The field at the launch points is linear in the
pixel brightness, so the field model's scores are linear functions of the pixels. Any such
classifier, with however many features, is a special case of multinomial logistic regression
on the pixels, which reaches 92.24%. The 5-point gain comes from the motion: a probe's landing
point depends nonlinearly on the image, because the field it feels at each moment depends on
where the image has already moved it.

**When during the flight does the digit become readable?** I recorded the probes' positions
and velocities every half time unit along the flight of the trained model and fitted a fresh
linear read-out (logistic regression on 10,000 training images) at each moment (Figure 2, blue).
At $t = 0$ every image gives the same state and the read-out can only guess the most common
digit (11.35%). Half a time unit later it reads 91.7% of the test images, about what a linear
model of the pixels achieves: a probe's displacement after a short time is close to
$a t^2 / 2$, which is linear in the image. The accuracy then climbs over the next two time
units, to 96.9% at $t = 2.5$. The nonlinear part of the computation, the part that a linear
model cannot do, accumulates as the probes fall.

Separately trained systems (orange) test the same idea with the launch conditions optimised
for each flight time. A flight of one time unit reaches 95.38% and a flight of two reaches
97.00%, close to the 97.12% of three. These are single runs, so the last difference (12 test
images) may be within the spread between seeds. The trained mass-to-light ratio grows as the
flight gets shorter: $\Upsilon$ = 5.07, 2.45 and 1.43 for $T$ = 1, 2 and 3. A probe's early
displacement scales as $\Upsilon T^2$ (5.1, 9.8 and 12.9), so the shorter flights make up part
of the lost time with stronger gravity, not all of it.

![Accuracy against flight time. Blue: the trained system ($T = 3$), with a new linear read-out fitted to the probes' state at time $t$ (10,000 training images; at $t = 0$ the accuracy is 11%, off the scale). Orange: systems trained from scratch for flight time $T$; $T = 0$ is the field read-out, in which the probes do not move.](figures/level0_flight_time.png){width=72%}

(The fresh read-out at $t = 3$ reaches 96.60%, below the trained model's 97.12%. It was
fitted to 10,000 images instead of 55,000, by a different method, after training; I did not
test which of these differences accounts for the gap.)

(The field model's parameter count, 2,123, excludes the 192 launch velocities, which it does
not use. It was trained with the same settings as the main model: optimiser, learning rates,
4 epochs. The order in which training images were drawn differs between the two runs.)

The reservoir control asks how much of the accuracy needs training of the physics at all. It
keeps the random initial launch positions and velocities and the initial mass-to-light ratio
(0.5), and trains only the 3,850 numbers of the read-out. A fixed physical system read by a
trained linear map is known as a physical reservoir computer (Tanaka et al., Neural Networks
2019). With one random draw of the launch conditions it reaches 93.14%, 0.9 points above
logistic regression on the pixels. So a linear map does better with random flights through
the digit's gravity than with the pixels themselves. Training the launch conditions and the
mass-to-light ratio then adds four more points.

Letting the probes attract one another (each with a trainable mass) gives 97.08%, four test
images fewer than the test-particle version. The mutual gravity of 64 light probes does not
improve the classifier here. TODO: compare with the spread between two seeds. This variant also passes the
physics checks: 97.09% with a four times smaller time step (again exactly one test prediction
changes), and a median relative change of
the total energy (including the probes' mutual potential energy) of $2.5 \times 10^{-4}$ over
the flight.

The interactive page re-runs this trained model in the browser. On the first test image of
each digit, the page and PyTorch give the same predicted class, and their probabilities
differ by at most 0.0005.

## 4.3 Is it the physics or the discretisation?

A model trained through a numerical integrator could exploit the integrator's errors rather
than the dynamics it approximates. Two checks say that this one does not.

- Evaluated with a four times smaller time step (120 steps of 0.025 instead of 30 steps of
  0.1, same flight time), test accuracy is 97.11% against 97.12%. One test image out of
  10,000 changes class.
- Energy is conserved. Each probe is a test particle in a static field, so its energy per
  unit mass is a constant of the motion, and so is the sum over probes. Over the flight the
  relative change of that sum is
  $2.5 \times 10^{-4}$ for the median image, $6.5 \times 10^{-4}$ at the 95th percentile and
  $1.0 \times 10^{-3}$ at worst (500 test images).

The trained system therefore computes with the continuous Newtonian flow. A real
gravitating system with these masses and launch conditions would classify the same way, as
far as the integrator can tell.

## 4.4 How the probes compute

**The flight is mildly chaotic.** For a test particle the tangent map of the flight is a
$6 \times 6$ matrix per probe, which I computed exactly with forward-mode differentiation (it
agrees with finite differences to $2 \times 10^{-9}$). The finite-time Lyapunov exponent of a
probe is the logarithm of the largest singular value of that matrix, divided by the flight
time. Over test images and probes the median is 0.48 per time unit, the 90th percentile 0.61
and the maximum 1.02. Over the flight of $T = 3$ the median probe therefore amplifies a small
change of its launch, or of the field it flies through, by a factor of about 4.2.

Interpretation: this is the useful regime. A probe that is not deflected at all would add
nothing to the field read-out; a strongly chaotic probe would amplify pixel noise as much as
the signal. The probes sit in between. I did not run a controlled experiment that varies the
degree of chaos, so this is an interpretation, not a result.

**How precisely must the probes be launched?** A real system could not place its probes
exactly. I added independent Gaussian errors of standard deviation $\sigma$ to every
coordinate of every launch position, kept everything else fixed, and measured test accuracy
(mean of three draws of the errors). Errors up to a tenth of a pixel change nothing; 0.3 pixel
costs half a point; one pixel, the softening length, costs more than seven points and leaves
the system worse than probes that do not move at all (Figure 3).

![Test accuracy when the launch positions of all 64 probes are perturbed by Gaussian errors (mean of three draws per point). The dashed line is the unperturbed model; the dotted line is the field read-out, in which the probes do not move.](figures/level0_launch_precision.png){width=62%}

Interpretation: the tangent maps of the previous paragraph amplify a launch error by a factor
of about four over the flight, so a launch error of 0.3 pixel becomes a landing error of
roughly one pixel, the softening length. This links the two measurements, but I did not test
it separately.

**How fast would a real one be?** Newtonian gravity has no built-in scale of length or time,
so the trained system could be built at any size. In the model's units the gravitational
constant is 1, neighbouring pixels are one unit apart, and a fully inked pixel has mass
$\Upsilon = 1.43$, the trained mass-to-light ratio. Choose a pixel spacing $L$, and give a
fully inked pixel the mass $\rho L^3$ of a cube of density $\rho$ that fills its cell. One
unit of model time then lasts $\sqrt{\Upsilon / (G \rho)}$, whatever $L$ is, and the flight
lasts three units. At the density of water that is 3.9 hours; at the density of osmium
(22.6 g/cm$^3$), 49 minutes. Up to a constant factor this time is the free-fall time of the
material, which sets the pace of every self-gravitating system, and no choice of size
changes it. So a gravitational computer built from ordinary matter would take between about
an hour and four hours to read one digit. (This ignores the practical problem that the
probes fly through the plane of the digit.) The launch precision, by contrast, scales with
the size: a tenth of the pixel spacing is 10 cm for pixels a metre apart.

**Which probes matter?** To see whether a few probes do most of the work, I replaced the six
measured numbers of one probe at a time by their mean over the test set and measured the loss
of accuracy. The most important probe costs 0.89 points, the median probe 0.12 points, and 35
of the 64 probes cost more than 0.1 point each. The computation is spread over many probes;
no single flight decides the class.

**A note on the MNIST test set.** The test accuracy differs between the two halves of the test
set: 96.14% on the first 5,000 images and 98.10% on the last 5,000. The evaluation network of
Section 5.1 shows the same split (98.06% and 99.32%), and the Fréchet distance between the two
halves in its feature space is 44.7, against 3.5 between two random class-balanced sets of
2,000 test images. So, for both models I measured, the second half of the MNIST test set
(in its original order) is easier than the first, and the two halves differ in their
distribution. This matters for anyone who evaluates on a part of the test set, and it is why
the generators in Section 5 are compared against random, class-balanced reference sets.

## 4.5 Scaling with the number of probes, and Fashion-MNIST

TODO: test accuracy for $H$ = 16, 32, 64, 128 (Figure S), and the Fashion-MNIST result with
its baselines.

## 4.6 Level 2: gravity inside a vision transformer

The Level 0 classifier is one physical system per image. The Level 2 test asks a different
question: inside a standard vision transformer, can gravitational mixing (Section 3.1) do the
job of softmax attention? The model cuts the image into 4 by 4 patches (49 tokens for MNIST, 64
for CIFAR-10), embeds each, and applies 4 transformer layers of width 128 with LayerNorm and an
MLP; the mean of the final tokens goes to a linear classifier. Only the token mixer changes
between models. Training: AdamW, learning rate $10^{-3}$ with warm-up and cosine decay, batch
128, 5 epochs on MNIST and 15 on CIFAR-10 (with random crops and flips), 5,000 training images
held out for validation.

TODO: results table (softmax; gravity N-body; gravity restricted with values) and
interpretation.

# 5. Image generators

## 5.1 Flow matching and how the generators are judged

Flow matching (rectified flow; Liu et al. 2022, Lipman et al. 2022) generates an image by
integrating a velocity field from noise $x_0$ at $t = 0$ to an image at $t = 1$. Training uses
the straight paths $x_t = (1 - t) x_0 + t x_1$ between a noise sample and a training image. The
velocity can be written in terms of an estimate of the clean image,
$v = (\hat{x}_1 - x_t)/(1 - t)$. All generators here are conditional on the digit class and use
classifier-free guidance (Ho and Salimans 2022) with weight 2: the model is also trained
without the class 10% of the time, and at sampling time the velocity is pushed away from the
unconditional one. Sampling uses 20 Euler steps, and the model's weights are an exponential
moving average of the training weights.

The samples are judged by a separate convolutional network trained on MNIST (98.69% test
accuracy), in two ways:

- Class accuracy: the fraction of samples that this network assigns to the class that was
  asked for.
- CNN-FD: the Fréchet distance between generated and real images, computed in the
  network's penultimate-layer features. This is the formula of the FID score in a different
  feature space, so its values are not comparable with published FID numbers. The reference
  set is a random, class-balanced set of real test images of the same size as the generated
  set. The distance between two such real sets (the "floor") is reported with each result.

## 5.2 Level 0: a photograph of falling stars

The flow-matching formula above has no parameters, so the whole model is the estimate
$\hat x_1(x_t, t, y)$, where $y$ is the class. In the Level 0 generator the estimate is computed
by gravity:

1. The noisy image $x_t$ is a fixed mass distribution on the plane $z = 0$. Pixel $p$ has mass
   $\Upsilon(t)\, \mathrm{softplus}(2 x_t[p])$, with $\log \Upsilon(t)$ linear in $t$. The softplus
   keeps the mass positive. It is the one step that is not physics, an input encoding of the
   same kind as "mass is proportional to brightness".
2. $H$ stars (test particles) are launched from positions and velocities that depend on the
   class and change linearly with $t$: $q(0) = Q_y + t R_y$, $v(0) = V_y + t S_y$. There are eleven
   launch configurations: one per digit and one for "no class", which is used for guidance.
3. The stars fall through the image's gravity for 30 leapfrog steps, as in the classifier.
4. The estimate $\hat x_1$ is a photograph of the final star field. Each star is a Gaussian spot
   of width $s$ at its $(x, y)$ position, dimmed by $\exp(-z^2 / 2 s_z^2)$ when it is out of the
   plane, and the exposure saturates: $\text{ink} = 1 - \exp(-b \sum_h \text{spot}_h)$ and
   $\hat x_1 = 2\,\text{ink} - 1$. The brightness $b$, spot size $s$ and depth of field $s_z$ are
   the only parameters of the camera.

Everything that is learned is a launch condition, a mass-to-light ratio or a camera setting.
With 128 stars that is $11 \times 128 \times 12 + 2 + 3 = 16{,}901$ numbers. The training loss is the
mean squared error of $\hat x_1$, which is the usual velocity loss weighted by $(1-t)^2$.

The finished sample is itself a photograph. The last Euler step starts at $t = 1 - 1/K$ (with
$K$ steps), so its length equals $1 - t$, and it carries the image exactly onto the guided
estimate: with guidance weight 2 the sample is twice the photograph taken with the class minus
the photograph taken without it, clipped to the range of the images. Without guidance every
sample is one photograph of 128 stars.

A pilot with 64 stars, trained for 400 steps (about 4 minutes), already draws recognisable
digits: 77.0% of 200 samples were read as the class that was asked for. Its CNN-FD was 540
against a floor of 44 at that sample size, so the samples are far from the real distribution
in the evaluation network's features. They are dotted strokes, which is what a photograph
of 64 point-like stars can make.

TODO: main run (128 stars, 4,000 steps): class accuracy, CNN-FD, samples (Figure G).

Does the gravity of the noisy image matter, or do the stars just draw a learned template for
each class? If the stars did not move, the photograph would depend only on the time and the
class, never on the noisy image, and every sample of a class would end as the same image. So
the dependence on the noisy image is the only source of variety among the samples. I measured
that variety crudely, as the mean pixel distance between two samples of the same class
(10 samples per class), divided by the same distance for 10 real test digits of that class
(`experiments/diversity.py`). A template would score 0. The pilot already scores 0.73 on
average over the classes (from 0.61 for fives to 1.02 for zeros). TODO: main run.

The interactive page runs the generator in the browser: each of its 25 steps simulates the
stars twice (with and without the class) and photographs them. From the same noise, the
page's final image differs from PyTorch's by at most $10^{-4}$ per pixel.

## 5.3 Levels 1 and 2: Hamiltonian and gravitational flow transformers

The comparison generators are patch transformers: the noisy image is cut into 4 by 4 patches,
each patch becomes a token of width 128, an embedding of the time and the class is added to
every token, and 6 layers later each token is mapped back to a patch of the velocity. The
Level 2 models differ only in the token mixer: softmax attention or gravitational mixing
(restricted, with values). The Level 1 model replaces the layers with Hamiltonian dynamics
(Section 3.3): one body per patch plus one body that carries the time and the class, all pairs
interacting through gravity in 8 heads, and isothermal sheets in place of the MLP. These
networks have 0.86 to 1.23 million parameters, 51 to 73 times as many as the star generator. All generators were
trained for 4,000 steps at batch 128 and sampled with the same sampler.

TODO: results table and interpretation.

# 6. Language models

## 6.1 Task and baselines

The task is next-character prediction on TinyShakespeare (1.1 million characters, 65 character
types). The first 90% of the text is for training and the last 10% for validation, as in
nanoGPT. The loss is cross-entropy in nats per character, estimated on a fixed set of 1,280
validation windows of 128 characters. Every transformer model sees the same 12.3 million
training characters (3,000 steps of 32 windows of 128 characters).

Smoothed n-gram models give a sense of scale. Table 5 lists them; the smoothing constant was
chosen on the validation set, which flatters these baselines slightly.

| model | validation loss (nats/char) |
|---|---:|
| 1-gram | 3.347 |
| 2-gram | 2.482 |
| 3-gram | 2.046 |
| 4-gram | 1.779 |
| 5-gram (best) | 1.750 |
| 6-gram | 1.979 |

Table: Character n-gram models with additive smoothing.

## 6.2 Level 2: the gravity transformer

All models in Table 6 have 4 layers of width 128, a context of 128 characters, and the same
optimiser, schedule and budget. Only the token mixer changes.

| token mixer | learned numbers | validation loss |
|:----------------------------------------------|---------:|---------:|
| softmax attention, 4 heads | 816,000 | 1.566 |
| gravity, restricted, values in 29 extra dimensions, 4 heads | 693,168 | 1.740 |
| gravity, N-body, 8 heads | 582,624 | 1.890 |
| gravity, restricted, 8 heads | 594,912 | 1.924 |
| gravity, restricted with values, normalised weights | TODO | TODO |
| gravity, restricted with values, Gauss law in 32 dimensions | TODO | TODO |

Table: Character-level language models on TinyShakespeare, equal training budget.

Every gravity variant learns: all of them beat the 3-gram model (2.046), and the best one, with
values, ties the best n-gram model (1.750 against 1.740). None comes close to softmax attention.
The gap between softmax and the best gravity variant, 0.17 nats per character, is about as
large as the gap between the best n-gram model and softmax.

The value dimensions make the largest difference. Restricted gravity improves from 1.924 to
1.740 nats when each head gets 29 extra dimensions for values, even though the model with
values has half as many heads. My interpretation is bandwidth. Without value dimensions a head
can only pass a three-dimensional displacement, so 8 heads deliver 24 numbers per token per
layer. With values, each head delivers a 32-dimensional acceleration, and 4 heads deliver 128
numbers, as many as softmax attention with 4 heads of width 32. The two runs also differ in
head count and in size (595,000 against 693,000 learned numbers), and I did not run the
variant that would separate these factors.

The N-body variant, in which each token is one body that attracts and is attracted, does
slightly better than the restricted variant with separate query and key positions (1.890
against 1.924). The difference is small for single runs, and I do not interpret it.

Where does the gap come from? The prediction at position $i$ of a window can use $i + 1$
characters, so the validation loss at each position shows how much history a model puts to
use (`experiments/loss_by_position.py`; Figure LMH). The n-gram models appear at their
history length, $n - 1$.

![Validation loss against the number of characters a prediction can use, which is its position in the window plus one. Positions are grouped in bins that double in width (1, 2, 3, 4, 5 to 8, 9 to 16, and so on); each point averages the positions in its bin over the same 1,280 validation windows. Red: the Level 0 model of Section 6.4; dashed red: the same model with its bodies held still. Grey squares: the n-gram count models, plotted at their history length $n - 1$.](figures/lm_history.png){width=80%}

Three things stand out.

- No model improves by more than 0.02 nats beyond the bin of 9 to 16 characters. At this
  scale none of them makes use of the full 128-character window.
- With three or fewer characters of history, the count models beat every trained model. My
  guess is that the trained models see such short histories too rarely: they make up 3 of
  the 128 predictions in each training window.
- The gap between softmax attention and gravity with values grows with history. With two
  characters it is 0.04 nats (2.156 against 2.193), with four 0.12 (1.724 against 1.840),
  and from nine characters on it stays near 0.18.

So gravity combines the last two or three characters about as well as softmax attention,
but makes less use of the characters before them. I did not establish why. Two candidate
explanations are tested by runs described next: that the unnormalised weights let the total
pull on a token grow with the number of tokens before it, and that the slowly decaying
three-dimensional force law keeps tokens that are far away in head space in the sum, so that
a head cannot single out a few of them. TODO: normalised and Gauss-law
results, and their curves in Figure LMH.

## 6.3 Level 1: the Hamiltonian language model

Each position in the text is a body in a 128-dimensional space. Its initial position is a
learned vector for its character plus a learned vector for its position; its initial velocity
is zero; its mass is computed once from its initial position and then stays fixed. Four
layers each apply one kick and one drift with time step 1. The force on a body has two parts
(Section 3.3): gravity between bodies, measured in 8 learned three-dimensional projections and
pulled back through the same projections, and the fields of 1,024 isothermal sheets per layer.
A body feels only the bodies of earlier characters. There is no LayerNorm inside the
dynamics; a LayerNorm and a linear map read the final positions as scores for the next
character. Training used the transformers' optimiser, schedule and budget (Section 6.2).

TODO: result.

## 6.4 Level 0: text as a cluster of constellations

Each character type $c$ (65 of them) is a constellation of $K = 8$ bodies with trainable
relative positions, velocities and masses. Position $i$ in the text launches the
constellation of its character from a trainable point $P_i$ with a trainable extra velocity
$U_i$; the launch points start on a line, one unit apart. For a context of 64 characters
that makes 512 bodies. They move for 8 leapfrog steps of 0.25 under softened gravity
($\epsilon = 0.5$).

Causality comes from the restricted problem: a body of the character at position $i$ feels the
bodies of characters at positions $j \le i$, and earlier characters do not feel later ones.
The next-character scores at position $i$ are a linear map of the final positions and
velocities of character $i$'s constellation, measured relative to its launch point.

If the bodies did not move, the read-out would see only the current character, and the model
could be at best a bigram model (2.482 nats per character). Any improvement over the bigram
loss must come from gravity carrying information from earlier characters. The model has
7,209 learned numbers.

It was trained for the same 3,000 steps with the same schedule shape as the transformers, but
with three differences: a ten times larger peak learning rate ($10^{-2}$), which I set by hand
for a model this small and did not tune; no weight decay, which would pull every body towards
the origin; and windows of 64 characters instead of 128, because the cost grows with the
square of the number of bodies. It therefore saw half as many training characters (6.1 million), and its validation
loss is measured on 64-character windows. The loss is averaged over every position of a
window, and early positions have little history, so this measurement is somewhat less
favourable than the transformers' 128-character windows. The comparison with the n-gram
models is nearly unaffected: the 5-gram model conditions on the four previous characters,
and every prediction in a 64-character window except the first three has at least that much
history.

The trained model reaches 2.101 nats per character, between the bigram model (2.482) and the
3-gram model (2.046). As a control I trained the same model with its bodies held still (no
leapfrog steps, everything else identical). It reaches 2.480, the bigram level, as it should.
So gravity carries information from earlier characters that is worth 0.38 nats per
character.

How far back does that information come from? The loss at each position (Figure LMH, red)
falls steeply over the first four characters of history and changes little after that.
To test it more directly, I took the trained model and switched off the pull of every
character more than $k$ places back, and measured the validation loss again:

| characters back that still pull | 1 | 2 | 4 | 8 | 12 | all |
|:---------------------------|---:|---:|---:|---:|---:|---:|
| validation loss | 3.013 | 2.456 | 2.180 | 2.112 | 2.104 | 2.101 |

Characters more than eight places back improve the loss by only 0.011 nats.

Interpretation: this is what an inverse-square law suggests. The launch points were free to
move, but training left them about one unit apart (between 0.84 and 1.03), so a character
eight places back is about eight units away. At that distance a point constellation pulls
about 46 times more weakly than its nearest neighbour does. Whether launch points placed
closer together would let the model read further back is a question I did not test.

At the first position of a window the model does worse than its own control (2.894 against
2.510). My guess is that the first constellation has no earlier bodies pulling on it, so it
ends its flight in a state that the read-out, which is shared by all positions, rarely saw
in training.

![The trained Level 0 language model reading a stretch of validation text (from The Taming of the Shrew). Left: all bodies at the end of their flight, seen from above; each character is written below the point from which its constellation was launched. The newest character, a line break, and the paths of its bodies are in blue. Right: the model's most likely next characters. The text continues with a second line break and the next speaker's name.](figures/lm_constellations.png){width=100%}

Figure LMC shows the model at work. The excerpt ends a speech. The model gives a second line
break, which would end the speech and call for a new speaker, a probability of 0.60. That is
what the text does. The other likely characters are capital letters, which start a new
verse line.

## 6.5 Samples

Each model continued the prompt "ROMEO:" for 600 characters (random seed 0, temperature 0.8,
sampling from the 20 most likely characters). The first lines of each:

softmax attention (1.566 nats per character):

    ROMEO:
    Thou must it wisely daughteress:
    I am will strange of thy hount bear? he hath
    been have said him stands, your waked many send
    And true nemitions of the stone.

gravity, restricted with values (1.740 nats per character):

    ROMEO:
    Thy forfends whenl fild callears by in the stren
    Thou would for bear chang think of lifes.

    Shepherd:
    No your wake a a comend with a none hands

the Level 0 model (7,209 learned numbers, 2.101 nats per character):

    ROMEO:
    Thare his theres:
    The our iner,
    And in whelstet ancour with that here hath thin beir is ighter best at of pordied we ancesend
    And trund-d have to the whot to a mandine to the the I this well ther.
    So I yepe, plair-mily mood not say, in come defle: this seing the thing.

Both transformers have learned the format of the play (speaker names in capitals followed by
a colon, verse lines) and most short English words. The Level 0 model has learned line breaks,
capitals at the start of lines, punctuation and many short words. This sample contains no
speaker names, but other samples do (the interactive page produced "AULIO:").

As a crude measure of how often the models invent words, I counted the share of words in each
sample that occur anywhere in the training text (`experiments/sample_words.py`):

| model | words in the training text |
|:----------------------------------------|---------:|
| softmax attention | 104 of 115 (90%) |
| gravity, restricted with values | 86 of 114 (75%) |
| gravity, N-body | 88 of 120 (73%) |
| gravity, restricted | 81 of 117 (69%) |
| Level 0 | 90 of 126 (71%) |
| Level 0, bodies held still | 46 of 129 (36%) |

Table: Share of the words in one 600-character sample per model that occur in the training text.

With one sample per model, differences of a few points mean little. The measure also favours
models that write many short, common words, as the Level 0 model does ("to the the I this").
What it does show is that the flight matters: with its bodies held still, the same model
invents more than twice as many words.

# 7. Related work

I searched the literature for about half an hour at the start of the project, and again for
two specific papers later. The search was shallow, so where I say I did not find something,
that means not found, not that it does not exist. I read abstracts, not full texts, except for
the sections of Chang et al. (2018) and Sander et al. (2021) that define their update rules,
which I checked because Section 3.2 relies on them.

**Physics as the network.** Wright et al. (Nature 2022) trained optical, mechanical and
electronic systems with backpropagation through a digital model of the physics, and called
them physical neural networks. The Level 0 models here are physical neural networks whose
physics is Newtonian gravity, simulated rather than built.

**Dynamical systems as networks.** Haber and Ruthotto (2017) read residual networks as
discretised ordinary differential equations and proposed Hamiltonian-inspired stable
architectures. Chang et al. (AAAI 2018) built reversible Hamiltonian, midpoint and leapfrog
networks. Sander et al. (ICML 2021) introduced momentum residual networks, which contain the
kick-drift step as a limiting case (Section 3.2). Gomez et al. (NeurIPS 2017) showed that
reversible residual networks can backpropagate without storing activations. Chen et al.
(NeurIPS 2018) made depth continuous with neural ordinary differential equations. Jin et al.
(2020) built symplectic networks (SympNets) that are symplectic by construction. Greydanus et
al. (NeurIPS 2019) used Hamiltonian mechanics in the other direction: their networks learn a
conserved energy from data in order to model physical systems, where the networks here are
physical systems used to process data. None of these uses gravity as the interaction.

**Tokens as particles.** Geshkovski et al. (2023) model a transformer as a system of
interacting particles on the sphere and study how the particles cluster. Latifi Jebelli
(2026) models transformer dynamics as particles with a two-body interaction law and gives a
universal family of interaction laws. Zhang (2026) relates the decay of positional
correlation in attention to a power law and to Newton's law of gravitation. In these works
the particle picture describes or analyses softmax attention, or shapes a positional term;
I did not find a model in which inverse-square gravity is the token-mixing operation.

**Fields of point charges in generative models.** Poisson flow generative models (Xu et al.,
NeurIPS 2022) treat the data as charges in a space with one extra dimension and generate by
following the electric field lines. That is the field of the whole data set in a
high-dimensional space. The Level 0 generator here uses the ordinary three-dimensional field
of one image at a time.

**Fast summation.** Kang et al. (2023) applied ideas from the fast multipole method to make
softmax attention cheaper. The particle-mesh solver of Section 3.5 comes from the same family
of N-body methods.

# 8. Engineering notes

**Hardware.** Everything ran on one machine with 4 CPU cores and about 16 GB of memory, with
no GPU. Runs were queued and executed two at a time with 2 threads each, so most timings in
this report were taken while another job was running.

**Gravity is slow on a CPU.** Softmax attention has years of dedicated kernel engineering
behind it; gravitational mixing has none. At batch 32 and 128 tokens, PyTorch's fused softmax
attention with 4 heads of width 32 took 3 ms forward and 7 ms backward. Gravitational mixing
with 16 heads of width 3 took 46 and 87 ms when written in plain PyTorch operations and
compiled with `torch.compile`, 101 and 183 ms without compiling, and 139 and 364 ms as a
hand-written kernel with its own backward pass, which I therefore dropped. The two calls do
different work, but per pair of tokens and per head a three-dimensional gravity weight needs
fewer arithmetic operations than a softmax weight (a few operations on three coordinates
against a 32-term dot product and an exponential). I attribute the gap to the software, not
the arithmetic.

For whole language models, a benchmark of single training steps gave 0.25 s for softmax
attention, 0.23 s for restricted gravity with values (4 heads) and 0.62 s for N-body gravity
(8 heads). The full 3,000-step runs, including evaluations and with another job running, took
16, 19 and 63 minutes.

**Static shapes.** `torch.compile` recompiles when tensor shapes change. MNIST digits have
different numbers of inked pixels, so the Level 0 models keep the 351 largest pixel masses of
every image (351 is the largest number of nonzero pixels in any MNIST image) and pad with zero
masses, which exert no force. The computation is exact and the shapes are fixed.

**A restart, and what it changed.** At about 01:33 UTC on the second day the machine
restarted and every running job died. One run lost 600 steps of work and one lost its final
evaluation. After that, every training script saves a checkpoint (model, moving-average
model, optimiser state, random-number state) every few hundred steps and resumes from it
when restarted. I checked that a run killed right after its first checkpoint and restarted
finishes with exactly the same numbers as an uninterrupted run, for the language-model,
classifier and generator scripts. The interacting-probe classifier had finished training and
saved its final weights when the restart killed its final evaluation; the evaluation was
rerun from the saved weights.

# 9. Limitations

**Scale.** All models are small and were trained for minutes to a few hours on a CPU. Whether
gravitational token mixing closes the gap to softmax attention at larger scale, or widens it,
is not known from these experiments.

**One run per configuration.** Every number comes from a single training run with seed 0,
except one repeat of the main classifier with a second seed (TODO: Section 4.2). I did not
measure the spread between seeds for any other model, so differences of a few tenths of a
percent on MNIST (tens of test images), or a few hundredths of a nat per character, should not
be read as differences between the models. I say so next to each comparison where it applies.

**No tuning.** The optimiser settings of the transformer models (learning rate $10^{-3}$, AdamW,
cosine schedule, batch 32, 3,000 steps) are the usual ones for small softmax transformers and
were not tuned for gravity. Over the last 1,000 steps the validation loss of the gravity model
(restricted, with values) fell by 0.108 nats against 0.058 for softmax, so a longer budget or
a tuned learning rate might narrow the gap. The comparison is at equal settings, which may favour the
architecture the settings were designed for.

**"Could be built."** The Level 0 models are simulations of Newtonian gravity, and the
checks of Section 4.3 show that they compute with the continuous dynamics. They are still
idealisations. The pixel masses are pinned in place and do not feel the probes; a real mass
distribution would itself move. The probes are test particles, which real bodies only
approximate. The force is softened at one pixel, as in every N-body code, which a real
system of point masses would match only if its bodies were extended clouds. And the read-out
is a linear map computed by a digital computer, except in the moons variant.

**The generator's input encoding.** In the Level 0 generator, pixel values in $[-1, 1]$
become masses through a softplus. This is an encoding of the input, like the
mass-to-light ratio, but it is a nonlinear one, and a purist could count it as computation
done outside the physics.

**Untried ideas.** The particle-mesh solver was built and tested but not used inside a
trained model. The Gauss-law kernel was tried in one language model only (TODO: confirm once
it has run).

# Appendix A. Reproduction

**Environment.** Python 3.13 with PyTorch 2.16.0 (CPU build), NumPy, SciPy and Matplotlib;
exact versions in `requirements.txt`. The data sets (MNIST, Fashion-MNIST, CIFAR-10,
TinyShakespeare) are downloaded and cached by `orrery/data.py`.

**Commands.** Every run in this report is one line of `jobs/queue.txt`, in the form
`name | command`; `experiments/jobqueue.py` runs them two at a time. Each run writes
`results/<name>/config.json` (all arguments), `log.jsonl` (training curve) and `final.json`
(final metrics). The figures come from `experiments/make_figures.py`, the run table in
Appendix B from `experiments/summarize_runs.py`, the interactive page from `web/build.py`
(checked against PyTorch by `web/verify_page.py`), and this PDF from `docs/build_pdf.sh`.

**Analyses.** Scripts that read trained models, outside the queue:
`analyze_newtonian.py` (Lyapunov exponents, launch precision, probe importance and the test-set
halves, Section 4.4), `probe_over_time.py` (Figure 2), `count_changes.py` (Section 4.3),
`diversity.py` (Section 5.2), `sample_words.py` (Section 6.5), and `export_flow.py` and
`export_lm.py` (the models on the interactive page). All are in `experiments/`.

**Tests.** `python -m pytest tests/` runs the 41 tests of Section 3.6.

**Seeds.** All runs use seed 0, except the repeats with seed 1, whose names end in `_s1`.
Since the restart, the classifier and vision scripts draw the
order of training images from a generator seeded by the seed and the epoch, so a resumed run
sees the same data as an uninterrupted one. Runs made before that change drew the order from
the global random generator, which is also seeded; they can be re-run with the earlier
version of the script in the git history.

**Lab notebook.** `NOTES.md` records every run, decision and correction in time order,
including the mistakes.
