---
title: "Orrery: neural networks made of celestial mechanics"
subtitle: "Image classifiers, image generators and language models whose computation is Newtonian gravity"
date: "December 2026 (24-hour autonomous exploration)"
---

<!-- DRAFT. Sections marked TODO are filled in as results arrive. -->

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

The work here has three parts.

1. A library, `orrery/`, of differentiable gravitational dynamics (softened forces,
   leapfrog integration, potentials and energies, a particle-mesh solver), tested against
   the physics it claims to implement.
2. Three levels of models, from a literal N-body simulation to gravity used as a module
   inside an otherwise standard network. The levels are kept apart so that no claim about
   one is mistaken for a claim about another.
3. For each kind of model the request asked for (image classifier, image generator,
   language model), at least one working instance, with baselines and controls.

All experiments ran on 4 CPU cores in about one day, so the models are small. The
comparisons are made at equal size and training budget, and they say what the gravitational
models do and do not do well at this scale. They say nothing about large scale.

# 2. Three levels of purity

**Level 0: Newtonian.** Only point masses in three-dimensional space and Newton's law of
gravitation (softened). The trainable quantities are physical: masses, initial positions
and initial velocities. The input enters as masses or initial conditions. The output is a
measurement of the final state, followed by at most one linear map; one variant has a fully
physical read-out. A Level 0 model is a simulation that could, in principle, be built out
of real masses (with the caveats in Section 3.8).

**Level 1: Hamiltonian.** Bodies live in a learned $d$-dimensional space. Every force is the
gradient of a potential: gravity between bodies, measured in several learned
three-dimensional projections ("heads"), and the fields of fixed self-gravitating sheets.
Each layer is one kick and one drift of the leapfrog method. There is no LayerNorm and no
other non-physical operation inside the dynamics. Input and output maps are linear.

**Level 2: Engineered.** Gravity replaces softmax attention as the token-mixing module of a
standard transformer, with LayerNorm and an MLP around it. This is the head-to-head test of
gravity against attention as a component.

# 3. Level 0: the Newtonian computer

## 3.1 Construction

The image is a fixed mass distribution. Pixel $p$ sits at a site $s_p$ on the plane $z = 0$
(grid spacing 1, image centred at the origin) with mass $\Upsilon \cdot b_p$, where $b_p \in [0, 1]$
is its brightness and $\Upsilon$ is a trainable mass-to-light ratio. The pixel masses do not move.

$H$ probe bodies start at trainable positions $q_h(0)$ and velocities $v_h(0)$. In the main
model they are test particles: they feel the image's gravity but exert none. They move for
$T = 3$ time units ($30$ leapfrog steps of $\Delta t = 0.1$) with softening $\epsilon = 1$ pixel and
$G = 1$. The final positions and velocities, $6H$ numbers, are mapped to ten class scores by
one linear layer.

The trainable parameters are the launch conditions ($6H$ numbers), $\Upsilon$, and the read-out
($6H \times 10 + 10$). For $H = 64$ that is 4,235 numbers in all, of which 385 are physical.
Training is backpropagation through the 30 leapfrog steps (cross-entropy loss, Adam).

Two variants change the physics:

- Interacting probes: each probe has a trainable mass and the probes attract each other as
  well as being attracted by the image.
- Moons: ten extra bodies, one per class, interact with everything. The class score is the
  height $z$ that the class's moon reaches at the end. This read-out has one trainable
  number (the unit of height), so the whole classifier is a physical system.

Two controls separate the contribution of the motion from that of the read-out:

- Field read-out: the probes do not move. The features are the image's gravitational
  field at the launch positions. This field is linear in the pixel brightness, so the
  classifier is a linear model of the image, with the same probes and the same number of
  features as the moving version.
- Reservoir: the probes keep their random initial launch conditions and only the read-out
  is trained.

## 3.2 Accuracy

Table 2 gives test accuracy on the 10,000 MNIST test images. All models were trained on the
first 55,000 training images; the last 5,000 served for validation.

| model | learned numbers | test accuracy |
|---|---:|---:|
| Newtonian computer, 64 test-particle probes | 4,235 | 97.12% |
| logistic regression on pixels | 7,850 | 92.24% |
| neural net 784-5-10 (ReLU) | 3,985 | 88.12% |
| neural net 784-100-10 (ReLU) | 79,510 | 97.04% |
| small convolutional net (two 5x5 conv layers, 4 and 8 maps) | 2,202 | 97.84% |

Table: Table 2. MNIST test accuracy of the Newtonian computer and pixel baselines. TODO: add the controls and variants.

The Newtonian computer is far better than any linear model of the pixels and as good as a
one-hidden-layer network with nineteen times as many parameters. It is worse than a small
convolutional network with half as many parameters. The comparison with the convolutional
network is the one to keep in mind: gravity is a workable computing medium here, not a
better one.

The read-out holds 3,850 of the 4,235 learned numbers, so one could suspect that it does the
work. Two facts argue against that. A linear read-out of the raw pixels (logistic
regression) has twice as many parameters and reaches only 92.24%. And the controls below
keep the read-out and remove the motion. TODO: control numbers.

## 3.3 Is it the physics or the discretisation?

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

# 4. Gravity as a layer: Levels 1 and 2

## 4.1 Gravitational token mixing

In a transformer each token is a vector $z_i \in \mathbb{R}^d$. Gravitational mixing (`GravMix`)
turns tokens into bodies. Each of $H$ heads is a small Euclidean space, three-dimensional by
default, so each head is literal three-dimensional space. Head $h$ places token $i$ at a point
$x_i = P_h z_i$ and gives it a mass $m_i = \mathrm{softplus}(w_h \cdot z_i + c_h)$. The output of the
head for token $i$ is the gravitational acceleration of body $i$:
$$ a_i = G_h \sum_j w_{ij} (x_j - x_i), \qquad w_{ij} = \frac{m_j}{(|x_i - x_j|^2 + \epsilon_h^2)^{3/2}}. $$
$G_h$ and $\epsilon_h$ are learned per head. The heads' outputs are concatenated and mapped back
to $d$ dimensions by a linear layer, as in attention.

Table 1 sets this beside softmax attention.

| | softmax attention | gravitational mixing |
|---|---|---|
| weight $w_{ij}$ | $\exp(q_i \cdot k_j)$, normalised over $j$ | $m_j / (r_{ij}^2 + \epsilon^2)^{3/2}$, not normalised |
| similarity | dot product | nearness in head space |
| decay | exponential in the logit | power law, $r^{-3}$ for $r \gg \epsilon$ |
| what is summed | value vectors $v_j$ | displacements $x_j - x_i$ |
| symmetry | none | Newton's third law, $m_i a_i = -m_j a_j$ |
| sign of weights | positive | positive (attraction only) |

Table: Table 1. Softmax attention and gravitational mixing.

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
on purpose, and the time-stepping map stays invertible and volume preserving (Section 4.2).

An option divides the weights by their sum, so a body accelerates toward the local centre
of mass. That is not Newtonian, and the models that use it say so.

## 4.2 First-order and second-order networks

A standard residual network updates $z \leftarrow z + F(z)$: the change of state is proportional to
the force, which is overdamped motion. Newtonian dynamics is second order. With a position
$q$ and a velocity $v$ per token, one layer is a kick and a drift:
$$ v \leftarrow v + \Delta t\, F_l(q), \qquad q \leftarrow q + \Delta t\, v. $$
For any force this map is invertible (undo the drift, then the kick) and has Jacobian
determinant 1 (Liouville's theorem). If the force is the gradient of a potential and there is
no causal mask, it is also symplectic. The second-order update is the momentum residual
network of Sander et al. (2021) with momentum parameter 1, and a special case of the leapfrog
networks of Chang et al. (2018).

## 4.3 Level 1: Hamiltonian networks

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

Because the dynamics are invertible, backpropagation does not need to store the
intermediate states: they can be recomputed backwards from the final state, as in reversible
residual networks (Gomez et al. 2017) and the leapfrog networks of Chang et al. The library
implements this (`orrery/reversible.py`) and tests it against ordinary backpropagation.

TODO: 4.4 to 4.8 results.

<!-- BLOCK: Level 0 generator method (goes into the generators section) -->

## Level 0 generator: a photograph of falling stars

Flow matching (rectified flow; Liu et al. 2022, Lipman et al. 2022) generates an image by
integrating a velocity field from noise $x_0$ at $t = 0$ to an image at $t = 1$, along the
straight paths $x_t = (1 - t) x_0 + t x_1$. The velocity can be written in terms of an estimate
of the clean image, $v = (\hat{x}_1 - x_t)/(1 - t)$. This formula has no parameters, so the whole
model is the estimate $\hat x_1(x_t, t, y)$, where $y$ is the class.

In the Level 0 generator the estimate is computed by gravity:

1. The noisy image $x_t$ is a fixed mass distribution on the plane $z = 0$. Pixel $p$ has mass
   $\Upsilon(t)\, \mathrm{softplus}(2 x_t[p])$, with $\log \Upsilon(t)$ linear in $t$. The softplus
   keeps the mass positive. It is the one step that is not physics, an input encoding of the
   same kind as "mass is proportional to brightness".
2. $H$ stars (test particles) are launched from positions and velocities that depend on the
   class and change linearly with $t$: $q(0) = Q_y + t R_y$, $v(0) = V_y + t S_y$. There are eleven
   launch configurations: one per digit and one for "no class" (used for classifier-free
   guidance; Ho and Salimans 2022).
3. The stars fall through the image's gravity for 30 leapfrog steps, as in the classifier.
4. The estimate $\hat x_1$ is a photograph of the final star field. Each star is a Gaussian spot
   of width $s$ at its $(x, y)$ position, dimmed by $\exp(-z^2 / 2 s_z^2)$ when it is out of the
   plane, and the exposure saturates: $\text{ink} = 1 - \exp(-b \sum_h \text{spot}_h)$ and
   $\hat x_1 = 2\,\text{ink} - 1$. The brightness $b$, spot size $s$ and depth of field $s_z$ are
   the only parameters of the camera.

Everything that is learned is a launch condition, a mass-to-light ratio or a camera setting.
With 128 stars that is $11 \times 128 \times 12 + 2 + 3 = 16{,}901$ numbers. The training loss is the
mean squared error of $\hat x_1$, which is the usual velocity loss weighted by $(1-t)^2$.

<!-- BLOCK: related work (goes near the end) -->

# Related work

I searched the literature for about half an hour at the start of the project. The search was
shallow, so where I say I did not find something, that means not found, not that it does not
exist. I read abstracts, not full texts, unless I say otherwise.

**Physics as the network.** Wright et al. (Nature 2022) trained physical systems (acoustic,
electronic, optical) with backpropagation through a digital model of the physics, and called
them physical neural networks. The Level 0 models here are physical neural networks whose
physics is Newtonian gravity, simulated rather than built.

**Dynamical systems as networks.** Haber and Ruthotto (2017) read residual networks as
discretised ordinary differential equations and proposed Hamiltonian-inspired stable
architectures. Chang et al. (AAAI 2018) built reversible Hamiltonian and leapfrog networks.
Sander et al. (ICML 2021) introduced momentum residual networks, whose update with momentum
parameter 1 is the kick-drift step used here. Gomez et al. (NeurIPS 2017) showed that
reversible residual networks can backpropagate without storing activations. Jin et al. (2020)
built symplectic networks (SympNets) that are symplectic by construction. None of these uses
gravity as the interaction.

**Tokens as particles.** Geshkovski et al. (2023) model a transformer as a system of
interacting particles on the sphere and study how the particles cluster. Latifi Jebelli
(2026) models transformer dynamics as particles with a two-body interaction law and gives a
universal family of interaction laws. Zhang (2026) relates the decay of positional
correlation in attention to a power law and to Newton's law of gravitation. In these works
the particle picture describes or analyses softmax attention, or shapes a positional term;
I did not find a model in which inverse-square gravity is the token-mixing operation.

**Fields of point charges in generative models.** Poisson flow generative models (Xu et al.,
NeurIPS 2022) treat the data as charges in a space with one extra dimension and generate by
following the electric field lines. That is the field of the data in a high-dimensional space.
The Level 0 generator here uses the ordinary three-dimensional field of one image at a time.

**Fast summation.** Kang et al. (2023) applied ideas from the fast multipole method to make
softmax attention cheaper. The particle-mesh solver in Section TODO comes from the same
family of N-body methods.

<!-- BLOCK: Level 0 language model method (goes into the language-model section) -->

## Level 0 language model: text as a cluster of constellations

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
could be at best a bigram model (2.482 nats per character on this split). Any improvement
over the bigram loss must come from gravity carrying information from earlier characters.
The model has 7,209 learned numbers.
