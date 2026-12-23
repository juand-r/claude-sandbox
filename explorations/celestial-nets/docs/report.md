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

TODO: results 3.2 to 3.8.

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
