---
title: "Gravity reads, draws and writes"
subtitle: "Machines that compute with one gravitational flight, and learn by flying it backwards"
date: "23 December 2026"
---

<!-- Numbers in double braces are filled from results/<run>/final.json by docs/fill.py when the PDF
is built (docs/build_pdf.sh). Do not type measured numbers by hand where a field exists. -->

# Summary

%%SUMMARY%%

# 1. The question and the rule

The task was to design and train neural networks that use the computations available in
celestial mechanics, and to build image classifiers, image generators and language models from
them. A later instruction made the task precise: every computation at inference time must be
done by evolving the dynamical system forward in time from some initial condition. Training may
be done in any way, and training by celestial mechanics as well would count for a great deal.

I read the rule strictly. A machine is allowed three things, and nothing else, when it answers:

1. Launch. The input and the trained numbers set the initial positions, velocities and masses of
   a set of bodies. This may involve looking up trained numbers, adding them, and scaling the
   input (for instance turning the brightness of a pixel into a mass).
2. Flight. The bodies move under their mutual gravity for a fixed time. This is the only place
   where the input and the trained numbers interact.
3. Observation. The answer is read off the final state in a way that a person with a telescope or
   a camera could: which group of moons ended highest, or what a photograph of the stars shows.

A trained linear map from the final state to class scores is excluded, and so are neural layers
before or after the flight and outer loops that feed one flight's output into the next (except
for the language model, which writes one character per flight, as any language model writes one
token per forward pass). Under this reading, most of what I built in the first half of the day
does not qualify: a classifier with a trained linear read-out, a generator that integrates a flow
over many flights, and transformers with gravitational attention. They are summarised in
Appendix B as reference points only.

The machines that do qualify are four:

| machine | input enters as | the flight | the answer is |
|---|---|---|---|
| XOR | two pinned stars, switched on or off | one moon | above or below the stars |
| reader | each pixel a pinned star, mass = brightness | ten swarms of moons fall through the digit | the digit whose swarm ends highest |
| painter | the class chooses a launch; chance nudges the heavy bodies | heavy bodies fling light stars | a photograph of the stars |
| writer | each of the last 16 characters launches a small constellation | every body attracts every other | the character whose swarm ends highest |

All four were trained by flying the system backwards (Section 3). No simulator was
differentiated.

# 2. How a machine is built

## 2.1 The gravitational system

All machines use the same physics. Bodies have positions $q_i$, velocities $v_i$ and masses
$m_i > 0$. The gravitational constant is 1, lengths are in pixels, and time is in arbitrary units.
Two bodies attract each other with the potential energy
$$ V_{ij} = -\frac{m_i m_j}{\sqrt{|q_i - q_j|^2 + \varepsilon^2}}, $$
which is Newton's law softened at distances below $\varepsilon$ (Plummer softening, common in
collisionless N-body simulations). Softening keeps close encounters finite; without it a moon
that passes through a star would gain an unbounded speed.

Some machines have pinned sources, bodies that attract but never move, like the stars of the
reader's digit. Some have light bodies whose pulls on each other are left out, like the reader's
moons. Every pull that is included acts in both directions (Newton's third law), so each machine
is a Hamiltonian system: its energy is conserved, and its flow preserves phase-space volume.

The flight is computed with the kick-drift-kick leapfrog method: half a step of velocity change,
a full step of motion, then the other half step of velocity change. Leapfrog has two exact
properties that the training method of Section 3 needs. It is symplectic, so it preserves the
geometric structure of Hamiltonian flow exactly, for any step size. And it is time-reversible:
reverse every velocity at the end, fly again for the same number of steps, and the bodies return
to where they started, up to rounding error.

A numerical method has a pitfall here. With a coarse time step, the computed motion can differ a
great deal from true gravity, and a trained machine can come to rely on that error. Its answers
would then be a property of the integrator rather than of gravity. I met exactly this problem in
the writer (Section 6.2). The rule I follow, therefore, is that every machine is also evaluated
with a time step four times smaller and four times as many steps, and that the answers must not
change. Where they would, I report the finer-step number.

The flights run on a small C program (orrery/nbody.c) that knows nothing about gradients, and on a
reference implementation in PyTorch; the two agree to rounding error. The web page re-runs every
machine with a third implementation in JavaScript.

## 2.2 Inputs, read-outs and trained numbers

An input can enter a flight in two ways. As mass: the reader turns each pixel of a digit into a
pinned star whose mass is the pixel's brightness times one trained mass-to-light ratio. Or as a
launch: in the writer, each character of the text launches a small constellation of bodies, whose
shape, velocity and masses are looked up in a trained table.

The answer is read by observation. For a classification, each class owns a swarm of moons, and the
answer is the class whose swarm has the highest centre of mass at the end of the flight. For
training, the heights of the swarms are multiplied by one trained number $\kappa$ and treated as
class scores in a softmax. For the reader, $\kappa$ only sets the unit of height: the answer is the
highest swarm whatever its value. The writer uses it at inference as well. To write varied text it
samples a character instead of always taking the highest swarm, and it does so by adding random
noise to each height before looking for the highest (Section 6.1); $\kappa$ sets how large that
noise is compared with the differences in height. For a picture, a camera photographs the final
positions of the stars.

The trained numbers of a machine are therefore physical quantities: launch positions and
velocities, masses, a mass-to-light ratio, the widths of a launch distribution, and a few
settings of the observation.

## 2.3 The smallest machine: one moon computes XOR

Two stars are pinned at $x = -1$ and $x = +1$ in the plane $z = 0$. Each input bit switches one
star on (mass $\Upsilon$) or off (mass 0). One moon is always launched from the same position with
the same velocity, and flies for 80 steps of 0.05. If it ends above the plane, the answer is 1;
below, the answer is 0.

XOR cannot be computed by any machine whose answer grows or shrinks steadily with each input: each
star alone must lift the moon, both together must not. Gravity provides the needed nonlinearity.
With seven trained numbers (the moon's launch position and velocity, and $\Upsilon$), plus the
unit $\kappa$ for the loss, 8 of 10 random starting launches learn XOR in 600 steps of training,
in about 9 seconds in total on one processor core (examples/xor.py). For all 10 trained launches
an independent reviewer found the same four answers with steps 4 and 16 times smaller and with an
adaptive high-order solver (Dormand and Prince, order 8, from scipy). The two launches that fail
stay near the plane for all four inputs, a local minimum of the training loss.

Figure 1 shows the four flights of one trained moon.

%%FIG_XOR%%

# 3. Training by flying backwards

## 3.1 Two ways to get a gradient

Training needs the gradient of a loss with respect to every trained number. The loss depends on
the final state of a flight, and the final state depends on the launch through hundreds of
leapfrog steps. The usual way to get the gradient is backpropagation: apply the chain rule to
every step of the flight in reverse order. This requires a differentiable simulator and either
stores the whole trajectory or recomputes it.

A Hamiltonian system offers a second way, which uses nothing but the system itself. López-Pastor
and Marquardt (2023) call it Hamiltonian echo backpropagation and describe it for physical
devices such as optical media. Here is the version for the leapfrog map, for which it is exact.

Write the state of the moving bodies as $z = (q, p)$, positions and momenta, with $p = m v$. One
flight maps the launch $z_0$ to the final state $z_T = \Phi(z_0)$. Training needs
$\partial L / \partial z_0 = J^\top g$, where $J$ is the Jacobian of $\Phi$ at $z_0$ and
$g = \partial L / \partial z_T$. The vector $g$ is cheap, because the observation is simple: for
the reader, $g$ is nonzero only for the heights of the moons, and is the derivative of a softmax
cross-entropy over ten numbers.

Two properties of the leapfrog flight give $J^\top$ without differentiating it.

- It is symplectic: $J^\top \Omega J = \Omega$, where $\Omega$ is the matrix that swaps positions
  and momenta and changes one sign, $\Omega = \begin{pmatrix} 0 & I \\ -I & 0 \end{pmatrix}$.
  Hence $J^\top = \Omega J^{-1} \Omega^{-1}$.
- It is reversible. Let $R$ flip the sign of every momentum. Then $R \Phi R = \Phi^{-1}$, so the
  inverse Jacobian is the Jacobian of an ordinary forward flight that starts from the reversed
  final state: $J^{-1} = R\, J(R z_T)\, R$.

Together,
$$ \frac{\partial L}{\partial z_0} = \Omega\, R\, J(R z_T)\, R\, \Omega^{-1} g. $$
The right-hand side contains $J$, not $J^\top$. The product of $J$ with a vector is the response
of a flight to a small change of its starting state, and that can be measured by flying. Written
out, the recipe is:

1. Fly forwards from the launch to the final state.
2. Reverse every velocity, and add a small error signal: move each position by
   $-\delta\, \partial L / \partial p_T$ and change each momentum by $-\delta\, \partial L /
   \partial q_T$. For the reader this is a small vertical kick to each moon, in proportion to the
   error of its swarm's score.
3. Fly forwards again for the same time. Without the error signal, this echo would arrive exactly
   at the reversed launch.
4. Divide the miss by $\delta$. The miss in momentum is $-\partial L / \partial q_0$, and the miss
   in position is $-\partial L / \partial p_0$.

A check on one free particle with $L = q_T$: the recipe gives $\partial L / \partial q_0 = 1$ and
$\partial L / \partial p_0 = T / m$, as it should.

## 3.2 Masses, and the pixels of an image

A mass is not a coordinate that moves, but it can be made one. Give each mass $m_i$ a conjugate
momentum $\pi_i$ that starts at zero. Because nothing depends on $\pi_i$, the mass never changes,
and $\pi_i$ collects $-\partial H / \partial m_i$ along the way. For a moving body the leapfrog
steps remain exact flows of this extended system:
$$ \text{kick: } \pi_i \mathrel{-}= h\, \frac{\partial V}{\partial m_i} = h\,\phi_i, \qquad
   \text{drift: } \pi_i \mathrel{+}= h\, \frac{|v_i|^2}{2}, $$
where $\phi_i$ is the gravitational potential at body $i$. So the extended flight is still
symplectic and reversible, and the echo delivers $\partial L / \partial m_i$ as the miss in
$\pi_i$. Along a flight, $\pi_i$ adds up $|v|^2 / 2 - \phi$ per unit time: the action of the body
per unit mass. The pinned stars of the reader's digit are treated the same way, with only the
kick. Their momenta give the gradient with respect to each pixel's mass, and from it the gradient
with respect to the mass-to-light ratio. (They would also give the gradient with respect to the
image itself.)

The implementation (orrery/flight.py) tracks the $\pi$'s only during the echo. Because the
$\pi$'s do not act back on the motion, their values in the forward flight cancel when two echoes
are compared.

## 3.3 Numbers: accuracy, cost, memory

The size of the error signal is a compromise between rounding error and the curvature of the
flight. I fly each echo twice, with $+\delta$ and $-\delta$, and take the difference of the two
arrivals. This central difference cancels the error of first order in $\delta$ and the rounding
error of the unperturbed return. The size is set so that no position or velocity changes by more
than about the cube root of machine precision. A cheaper variant flies one echo and compares it
with the launch itself; it needs a larger signal (ten times the square root of machine
precision) and is less accurate.

I measured the four combinations of one or two echoes and single or double precision on partly
trained machines, against backpropagation in double precision:

| how the gradient is found | writer: error | time | reader: error | time |
|---|---|---|---|---|
| backpropagation, single precision | 2.8e-6 | 0.58 s | 6.6e-7 | 1.06 s |
| 2 echoes, double precision | 1.9e-7 | 0.062 s | 8.8e-7 | 0.30 s |
| 1 echo, double precision | 1.7e-6 | 0.056 s | 9.4e-7 | 0.21 s |
| 2 echoes, single precision | 6.3e-3 | 0.024 s | 3.9e-4 | 0.11 s |
| 1 echo, single precision | 3.7e-2 | 0.018 s | 3.2e-3 | 0.06 s |

The error is the relative difference of the full gradient vector, for 16 flights; the times are
from a computer shared with other jobs, so only their ratios mean something. In double precision
the echo is as accurate as backpropagation, and 3.5 to 9 times faster here, because the echo
runs on the plain C simulator while backpropagation runs through PyTorch. That comparison is
between implementations, not between methods; a backpropagation written in C would be faster.

The training runs below use single precision, with two echoes for the writer and the painter and
one for the reader. A gradient error of a few parts in a thousand is far below the noise of a
minibatch. Before the first step of each run, the two gradients are compared on eight examples
and the difference is logged; all evaluations fly in double precision.

The echo stores only the launch and the final state, so its memory does not grow with the number
of steps. Backpropagation stores every step. For one gradient on four windows of the writer (290
bodies), I measured how much the peak memory of the process grew:

| Steps of the flight | 8 | 16 | 32 | 64 | 128 |
|---|---|---|---|---|---|
| Backpropagation (MB) | {{echo_memory.autograd.8:.0f}} | {{echo_memory.autograd.16:.0f}} | {{echo_memory.autograd.32:.0f}} | {{echo_memory.autograd.64:.0f}} | {{echo_memory.autograd.128:.0f}} |
| Echo (MB) | {{echo_memory.echo.8:.1f}} | {{echo_memory.echo.16:.1f}} | {{echo_memory.echo.32:.1f}} | {{echo_memory.echo.64:.1f}} | {{echo_memory.echo.128:.1f}} |

I met the difference in practice. My first training script compared the two gradients on a full
batch of 128 digits; with backpropagation the process needed 7.4 GB, and the operating system
stopped the run.

## 3.4 What the echo needs, and what remains digital

The echo needs a Hamiltonian system: forces that come from a potential energy, pulls that act
in both directions, positive masses, a fixed time step and no friction. Three consequences shaped
the machines.

First, the language model must be a closed system. A causal language model, in which earlier
characters do not feel later ones, breaks Newton's third law and with it the symplectic
structure. In a test on five bodies and eight pinned stars with such a mask, the leapfrog was still
reversible, but the echo's gradients differed from backpropagation's by 161% for the launch
positions, 84% for the launch velocities and 23% for the mass-to-light ratio (relative difference of
the gradient vectors); without the mask they agreed to 1e-9 (tests/test_echo.py). The writer therefore lets every body attract every other body, and
predicts one character per flight.

Second, the painter's stars must have mass. The photograph depends only on the stars, so the
error signal is injected into the stars. For it to reach the heavy bodies on the way back, the
stars must pull on the heavy bodies, however slightly. A reviewer measured the relative error of
the echo's gradient for the heavy bodies' launch positions: 3e-8 with stars of mass 0.01, 6e-4
with mass 1e-6, and more than 100% with mass 1e-10. A body that cannot pull cannot send the
error back.

Third, the flight must not be too sensitive. The echo measures a slope by sending back a small
disturbance. If the flight amplifies small disturbances strongly, as flights with close encounters
do, the disturbance does not stay small, and the measured difference is no longer the slope. The
echo then returns a wrong gradient without any other sign of trouble. In the review, a system of six
bodies with strong encounters gave a relative error of 3e-6 after 4 time units, 1e-3 after 6, and
28% after 9. This is not only a danger on paper: it is how my first long training run of the writer
failed (Section 6.3). In two-echo mode there is a check that costs no extra flight. The two arrivals
lie on opposite sides of the launch, so their mean must return to the launch state; how far it
misses shows how nonlinear the flight was. The training script logs this number.

Three parts of training remain digital. The error signal at the end (a softmax derivative over
ten or 65 numbers, or the difference between two pictures) is computed, not flown. So is the
division of the miss by $\delta$. And the update of the trained numbers is made by the Adam
optimiser. López-Pastor and Marquardt propose a physical way to apply the update, a dissipative
step that turns the momentum miss into a change of the parameter; I did not simulate it.
%%PLAIN_GD%%

# 4. The reader: ten swarms fall through a digit

## 4.1 Setup

A handwritten digit from MNIST (LeCun et al. 1998) is 28 by 28 pixels with brightness from 0 to
255. The reader turns each pixel with any ink into a star pinned at its place in the plane $z =
0$, one pixel apart, with mass equal to its brightness (scaled to 0 to 1) times a trained
mass-to-light ratio $\Upsilon$. Blank pixels exert no force and are left out.

Ten swarms of 100 moons each, one swarm per digit, are launched from trained positions and
velocities that are the same for every input. The moons feel the stars of the digit but not each
other, so they are test particles, and their own mass does not matter. They fly for 30 steps of
0.1 time units with softening $\varepsilon = 1$ pixel. The answer is the digit whose swarm's
centre of mass ends highest.

The trained numbers are the 1,000 launch positions and 1,000 launch velocities (6,000 numbers),
$\Upsilon$, and the unit $\kappa$: 6,002 in total. Launch positions start uniformly in a box over
the digit, 28 pixels wide and up to three pixels above or below the plane; launch velocities start
as normal random numbers with a standard deviation of 0.1.

Training uses the standard split: 55,000 training images, the last 5,000 of the official
training set for validation, and the 10,000 test images once at the end. Each step takes 128
images; the loss is the cross-entropy of the softmax of $\kappa$ times the swarm heights. The
gradients come from one echo per image in single precision (Section 3.3), and Adam updates the
trained numbers with a learning rate of 0.1 for positions and velocities and 0.03 for the
logarithms of $\Upsilon$ and $\kappa$, with a cosine decay over eight epochs.

How this setup was chosen. In pilots of one epoch (430 steps), swarms of 25 moons per digit
reached 95.2% on the validation set and swarms of 100 reached 96.0%, both with a learning rate of
0.1. With 25 moons, a rate of 0.3 reached 95.7%, a difference of 27 of 5,000 images; I kept 0.1 for
the long run and did not test 0.3 with 100 moons. A rate of 0.03 was behind on the training batches
after 172 steps (running mean of the loss 1.13, against 0.66 with 0.1) and was stopped. In single
precision with one echo, the gradient at the first step differed from that of double-precision
backpropagation by 1.3% (relative difference of the whole gradient vector).

## 4.2 Results

%%READER_RESULTS%%

## 4.3 What does the work

%%READER_ABLATIONS%%

# 5. The painter: eight heavy bodies scatter a cloud of stars

## 5.1 Setup

The painter is asked for a digit class and returns a 28 by 28 picture of a digit of that class.
Each class owns a cloud of 128 stars, launched from trained positions and velocities with no
chance involved, and eight heavy bodies. The heavy bodies' launch is where the randomness enters:
each heavy body starts at a trained class mean plus a trained width times a random number drawn
from a standard normal distribution, separately for each coordinate of position and velocity.
These 48 random numbers are the painter's only source of chance. Different numbers deflect the
stars differently, and so the same class gives different pictures.

The stars have mass 0.01 and the heavy bodies start with mass 6 (the masses of the heavy bodies
are trained and shared by the classes). Heavy bodies attract each other and the stars, and the
stars pull back on the heavy bodies, but the stars do not attract each other. Leaving those pulls
out keeps the cost down and changes the pictures little: in the review, putting them back changed
the pixels of a pilot painter by 0.011 (root mean square, on a scale from $-1$ to $1$). Every
included pair pulls both ways with equal force, so the system has a potential energy and the echo
is exact for it. The flight is 30 steps of 0.1 with softening 1.

The photograph turns the final positions of the stars into a picture. A sheet of light lies
around the plane $z = 0$, with a Gaussian profile of thickness $s_z$: a star at height $z$ is lit
with brightness $\exp(-z^2 / 2 s_z^2)$. Each lit star leaves a Gaussian spot of width $s$ on the
film, the light of all spots adds up, and the film saturates: a pixel that received light $L$
shows ink $1 - \exp(-bL)$, rescaled to the range from $-1$ to $1$. The three numbers $s$, $s_z$
and $b$ are trained. They are the only trained numbers that act after the flight.

The trained numbers are the stars' launch positions and velocities for each class (7,680), the
heavy bodies' class means (480), their masses (8), their widths (48) and the three settings of
the camera: 8,219 in total.

## 5.2 How it was trained

A generator needs a training objective that compares a distribution of pictures with a
distribution of real digits. I used conditional implicit maximum likelihood estimation (IMLE).
The method is due to Li and Malik (2018); the conditional form used here follows Li, Zhang and
Malik (2019). For each real training digit, the painter draws 16 random launches of the digit's
class and photographs all 16. The photograph nearest to the real digit, in squared error per
pixel, is then pulled towards it by one gradient step. The authors' argument is that every real
example must end up near some sample, so that the generator cannot simply leave out kinds of
digit; I did not test that argument here beyond the diversity measurements in Section 5.4.

The gradient of the squared error comes from two echoes per picture in single precision. Adam
updates the trained numbers with a learning rate of 0.03 (0.01 for the logarithms of masses,
widths and camera settings), with batches of 128 real digits, for 4,290 steps, which is ten
passes through the 55,000 training images.

How the objective was chosen. I also tried a second objective in which every real digit keeps its
own guess of the launch numbers that would draw it, and the guesses move by Langevin dynamics
while the machine trains (an alternating scheme in the spirit of Han et al. 2016). In pilots on
the validation set it reached about the same squared error (0.167 against 0.161 for IMLE) and
class accuracy (98.1% against 99.2%), and its pictures looked less clean. It also needed, at
sampling time, a fitted Gaussian distribution per class with a full 48 by 48 matrix applied to
the random numbers before the launch; a careful reader would call that matrix a linear layer.
IMLE needs nothing of the kind, so it is the main method.

## 5.3 How the pictures are judged

There is no single accepted number for the quality of generated digits. I report three, all
computed with a small convolutional network trained separately on MNIST for evaluation only
(98.69% test accuracy); it is not part of any machine.

- Class accuracy: the fraction of 2,000 samples, 200 per class, that the evaluation network
  classifies as the class that was asked for.
- CNN-FD: the Fréchet distance between the evaluation network's features of the 2,000 samples and
  of 2,000 real test digits, 200 per class. This is the recipe of the Fréchet Inception Distance
  (Heusel et al. 2017) with a small MNIST network in place of the Inception network, so its values
  are comparable only within this project. Lower is better. The distance between two disjoint sets
  of real test digits of the same size is 3.54; that is the floor.
- Pictures, which the reader can judge directly (Figure 5).

## 5.4 Results

%%PAINTER_RESULTS%%

# 6. The writer: a closed system of 290 bodies predicts the next character

## 6.1 Setup

The writer reads the last 16 characters of a text and predicts the next one. The text is
TinyShakespeare, a file of 1,115,394 characters from Shakespeare's plays with 65 distinct
characters, collected by Karpathy for his char-rnn experiments. The first 90% is the training text
and the last 10% the validation text.

Each of the 16 characters launches a constellation of 8 bodies. The constellation depends on the
character and on the position (slot) it occupies in the window: body $k$ of character $c$ in slot
$j$ starts at the slot's trained position plus a trained offset for $(j, c, k)$, with the slot's
trained velocity plus a trained velocity for $(j, c, k)$, and has a trained mass for $(j, c, k)$.
The 16 slots start at directions spread evenly over a sphere around a central region, at
distances from 1.5 to 3.0. In addition,
32 hidden bodies start from trained states that do not depend on the text, and 65 swarms of 2
moons each, one swarm per character type, start from trained states near the centre. That makes
$16 \times 8 + 32 + 130 = 290$ bodies.

Every body attracts every other body, moons included. A flight is therefore one solution of the
softened 290-body problem, with nothing fixed and no external force. The flight lasts one time
unit, in 8 steps of 0.125, with softening 0.5. Section 6.2 explains why these numbers and not
others.

The predicted character is the one whose swarm ends highest. To write varied text, the writer
draws the next character at random instead, with probability proportional to $\exp(\kappa h_c /
\tau)$, where $h_c$ is the height of swarm $c$ and $\tau$ a temperature. It does so without
computing any probability: it adds an independent random number from a Gumbel distribution,
scaled by $\tau / \kappa$, to each measured height and again takes the highest. That this gives
exactly the softmax distribution is a standard property of the Gumbel distribution, and in the
review a chi-square test on the sampled characters agreed with it (p-values 0.32 to 0.77 in five
tests). Writing $n$ characters takes $n$ flights, each from the last 16 characters.

The trained numbers are the 16 tables of offsets, velocities and masses (58,240 numbers), the slot
positions and velocities (96), the hidden bodies (224), the moons' launch states (780), and
$\kappa$: 59,341 in total.

Training draws random windows from the training text, 256 per step, and minimises the
cross-entropy of the softmax of $\kappa$ times the swarm heights. Gradients come from two echoes
per window in single precision; Adam updates with a learning rate of 0.1 (0.03 for the logarithms
of the masses and of $\kappa$) for 20,000 steps.

## 6.2 A writer that computed with the integrator's error

The first writer flew 8 steps of 0.25 with softening 0.5. It appeared to learn: after 400 training
steps, its loss on 1,000 validation positions was 2.76 nats per character. A reviewer then flew the
same trained numbers over the same time with finer steps, and the result fell apart. I repeated the
measurement with a script of my own (experiments/step_check.py):

| Steps | Step size | Loss | Median energy error | Same answer as with 64 steps |
|---|---|---|---|---|
| 8 (as trained) | 0.25 | 2.758 | 52% | 23% |
| 16 | 0.125 | 3.161 | 2.1% | 91% |
| 32 | 0.0625 | 3.212 | 0.08% | 99% |
| 64 | 0.03125 | 3.215 | 0.008% | 100% |

As the step shrinks, the loss converges, and it converges to 3.2. That is hardly better than
knowing only how frequent each character is (3.35 on the whole validation text). At the step used in
training, the energy of a flight, which gravity conserves, was wrong by half its value.

Interpretation. Leapfrog with a step that is too large for the motion is still a well-defined
map from launch to landing. It is even symplectic and time-reversible, which is why the echo kept
returning exact gradients for it and nothing in training looked wrong. But it is not a faithful
picture of bodies under gravity, and training found close encounters in which the coarse map does
something useful that the true motion does not do. The trained machine was computing with the
integrator's error.

Two changes followed. First, a rule for every machine: each is also flown at a quarter of its step
with four times as many steps, and the number at the finer step is the reported result. During
training, the writer's validation loss is measured at both steps, and the training script prints
a warning when they differ by more than 0.02 nats. Second, the writer's flight was chosen among
settings for which the two agree after training. Three pilots of 800 steps (validation loss on
4,000 positions, at the training step / at a quarter of it):

| Softening | Steps × step size | Flight time | Loss at the training step | Loss at a quarter of it |
|---|---|---|---|---|
| 1.0 | 8 × 0.25 | 2 | 2.192 | 2.212 |
| 0.5 | 16 × 0.125 | 2 | 2.233 | 2.256 |
| 0.5 | 8 × 0.125 | 1 | 2.219 | 2.220 |

The first two settings showed a gap that grew during training (in the first, 0.005, 0.016 and
0.019 at three successive checks). The third did not, and it is the cheapest, so the main run uses
it.

A second error was in the physics itself. The first full writer let the moons feel the other
bodies but not each other, to save time. The moons are light, but there were 260 of them, 14% of
the total mass at the start, and in the review switching their mutual pulls on changed the predicted
character in 85% of 80 windows of a pilot trained without them. The present writer includes every pair.

%%WRITER_MASSES%%

## 6.4 Results

%%WRITER_RESULTS%%

# 7. Related work

%%RELATED%%

# 8. Limitations

**These are simulations.** Nothing here was built. The machines run on a program that integrates
Newton's equations, and the check at a quarter of the step shows only that the program follows the
equations closely enough for the answers not to depend on it.

**The systems are idealised.** Gravity is softened at a length of the order of a pixel, which real
point masses do not do; extended clouds would. The reader's pixels are pinned in place. A real
digit made of masses would collapse under its own pull, and the reader would then fail (Section
4.3). The reader's moons and the painter's stars do not attract each other. Only the writer is a
complete system in which every body attracts every other.

**Some arithmetic happens outside the flight.** Before the flight, trained numbers are looked up
and added, and the brightness of a pixel or a random number is multiplied by a trained number.
After the flight, heights are averaged over each swarm, and the painter's photograph adds up the
light of the stars and saturates. For the painter this is not small: computing the photograph
takes longer than the flight (0.27 against 0.06 milliseconds per picture in the review). A camera
would do this for free; the program does not.

**Part of the training is digital.** The flights and the gradients are gravitational. The error
signal, the division by its size, and the Adam update are computed (Section 3.4).

**The models are small, and ordinary networks do better.** A convolutional network with about a
third of the reader's trained numbers reads digits better, and a neural network with as many trained numbers as
the writer predicts text better. I make no claim that gravity is a good substitute for either.

**Few repetitions.** %%SEEDS%%

**Validation text is also the test text.** The writer has no separate test set. Its settings were chosen on
4,000 positions of the validation text, and the final number is computed on all of it. The tables
it is compared with use the same text in the same way.

# Appendix A. Reproduction

**Environment.** Python 3.13.18 with PyTorch 2.16.0 (processor only), NumPy 2.5.5, SciPy 1.18.1 and
Matplotlib 3.11.2 (`requirements.txt`), gcc 13.3, on a virtual machine with four processor cores
(Intel Xeon, 2.1 GHz) and 16 GB of memory. The data sets are downloaded and cached by
`orrery/data.py`.

**Code.** The flight and the echo are in `orrery/flight.py`, the C simulator in `orrery/nbody.c`, the
three machines in `orrery/machines.py`, their training in `experiments/train_machine.py`, and the XOR
machine in `examples/xor.py`. The C simulator needs Linux on an x86 processor and a C compiler; the
option `engine="torch"` of `fly` works everywhere, more slowly.

**Main runs.** %%COMMANDS%%

**Analyses.** `experiments/take_apart.py` (Sections 4.3, 5.4 and 6.4), `experiments/step_check.py`
(Section 6.2), `experiments/echo_memory.py` (Section 3.3), `experiments/figures.py` (all figures).
The numbers in this report are filled in from the files these programs write to `results/`, by
`docs/fill.py`, except where the text says that a number comes from the review.

**The review.** Before the main runs, four automated reviewers examined the mathematics, the C
simulator, the machines against the rule of Section 1, and the training protocol, and four more tried to
refute their findings. They reported 46 defects, of which 9 were refuted. The two that mattered most
are described in Section 6.2.

**Page.** `web/build.py` builds the interactive page from the trained machines, and
`web/verify_page.py` checks that the page computes the same answers as the Python code.

**Lab notebook.** `NOTES.md` records every run, decision and correction in time order, including the
mistakes.
