<!-- Draft of the report section on training by celestial mechanics. Merge into report.md
during the restructure; fill the TODOs from results/<run>/final.json and the echo tests. -->

## Training by celestial mechanics: the echo

Backpropagation through a simulated flight applies the chain rule to every leapfrog step in
reverse order, using the stored trajectory or a trajectory recomputed by running the
integrator backwards (Section 3.4). A Hamiltonian system offers a second way to get the same
gradient, which uses nothing but the system itself. López-Pastor and Marquardt (2023) call it
Hamiltonian echo backpropagation and describe it for physical devices such as nonlinear
optical media. Below is the version for the leapfrog map, which is exact.

Write the state of the moving bodies as $z = (q, p)$, positions and momenta, with $p = m v$.
One flight maps the starting state $z_0$ to the final state $z_T = \Phi(z_0)$, and the loss
$L$ depends on $z_T$ through the read-out. Training needs $\partial L / \partial z_0 = J^\top
g$, where $J$ is the Jacobian of $\Phi$ at $z_0$ and $g = \partial L / \partial z_T$. The
vector $g$ is cheap, because the read-out is simple: for the classifier it is nonzero only
for the heights of the ten moons.

Two properties of the flight give $J^\top$ without differentiating the flight.

- The flight is symplectic: $J^\top \Omega J = \Omega$ with $\Omega = \begin{pmatrix} 0 & I
  \\ -I & 0 \end{pmatrix}$. Kick-drift-kick leapfrog has this property exactly, for any step
  size, when the forces derive from a potential energy and the masses are fixed.
- The flight is reversible. Let $R$ flip the sign of every momentum. Flipping, flying and
  flipping again undoes a flight: $R \Phi R = \Phi^{-1}$. Leapfrog has this property
  exactly too.

The first property gives $J^\top = \Omega J^{-1} \Omega^{-1}$ and the second gives $J^{-1} = R
J(R z_T) R$, the Jacobian of an ordinary forward flight that starts from the time-reversed
final state. Together,
$$ \frac{\partial L}{\partial z_0} = \Omega\, R\, J(R z_T)\, R\, \Omega^{-1} g. $$
The right-hand side contains $J$, not $J^\top$. The product of $J$ with a vector is the
response of a flight to a small change of its starting state, and that can be measured by
flying. Written out, the recipe is:

1. Fly forwards from $z_0$ to $z_T$.
2. Reverse every momentum and add a small error signal: move each position by
   $-\delta\, \partial L / \partial p_T$ and change each momentum by $-\delta\, \partial L /
   \partial q_T$.
3. Fly forwards again for the same time. Without the error signal this echo would arrive
   exactly at the reversed starting state $(q_0, -p_0)$.
4. Divide the deviation of the arrival by $\delta$. The deviation of the momenta is $-\partial
   L / \partial q_0$ and the deviation of the positions is $-\partial L / \partial p_0$.

On a single free particle with $L = q_T$ the recipe gives $\partial L / \partial q_0 = 1$ and
$\partial L / \partial p_0 = T$, as it should. For the classifier the error signal is a
vertical kick to each moon, in proportion to the error in its score.

A parameter of the forces can be trained the same way if it is made into a coordinate that
never moves. The mass-to-light ratio $\Upsilon$ scales the potential of the image. I give it
a conjugate momentum $\pi_\Upsilon$ that starts at zero and receives kicks of $-\partial V /
\partial \Upsilon$ like any other momentum. $\Upsilon$ has no kinetic energy, so the drift
never changes it, and the extended flight is still symplectic and reversible. The echo then
delivers $\partial L / \partial \Upsilon$ as the deviation of $\pi_\Upsilon$.

Two numerical choices. I fly each echo twice, with $+\delta$ and with $-\delta$, and take the
difference of the arrivals; this cancels the error of first order in $\delta$ and the
rounding error of the unperturbed return. All three flights run in double precision. The
optimiser (Adam, with the same settings as for backpropagation) then applies the update
outside the physics. López-Pastor and Marquardt also propose a physical way to apply it, a
dissipative step that turns the momentum kick into a change of the parameter; I did not
simulate that step.

The echo needs symmetric forces (Newton's third law), fixed masses, a static external field
and an energy that splits into kinetic plus potential terms. It does not apply to the language
model, whose causal rule (earlier characters do not feel later ones) breaks the third law and
with it the symplectic structure. The tests check this: with a causal mask the echo gradient
no longer matches backpropagation (TODO: numbers from tests/test_echo.py).

Agreement and cost: TODO (relative gradient difference on real batches; time per step of echo
and backpropagation; memory).
