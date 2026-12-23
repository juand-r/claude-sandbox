# Design: neural networks made of celestial mechanics

This note fixes the definitions used in the code (`orrery/`) and the report.

## 1. The primitive: softened Newtonian gravity

Bodies have positions x_i, velocities v_i and masses m_i. With Plummer softening eps
(the potential of a Plummer sphere of radius eps, standard in N-body simulation):

    U_ij = -G m_i m_j / sqrt(|x_i - x_j|^2 + eps^2)
    a_i  = G sum_j m_j (x_j - x_i) / (|x_i - x_j|^2 + eps^2)^(3/2)

Read as a neural-network operation, the acceleration is a weighted sum over other
bodies with weights w_ij = G m_j K(|x_i - x_j|), K(r) = (r^2 + eps^2)^(-3/2). It has
the same shape as attention: an N x N weight matrix applied to N vectors. The
differences from softmax attention:

| property                  | softmax attention              | gravity                                   |
|---------------------------|--------------------------------|-------------------------------------------|
| weight                    | exp(q_i . k_j) / sum           | m_j / (r_ij^2 + eps^2)^(3/2), unnormalised |
| similarity                | dot product                    | distance (proximity in head space)        |
| decay with distance       | exponential in the logit       | power law, r^-3 for r >> eps               |
| what is aggregated        | separate value vectors         | displacements (x_j - x_i)                  |
| symmetry                  | none (q != k)                  | Newton's third law (m_i a_i = -m_j a_j)    |
| sign                      | weights >= 0                   | attraction only (m >= 0)                   |

## 2. Three levels

Level 0 (Newtonian). Only point masses in 3-D and the law above. Trainable quantities
are physical: masses and initial conditions. Inputs become masses (image brightness
times a mass-to-light ratio) or initial conditions. The output is a measurement of the
final state, mapped linearly to class scores, or a fully physical measurement (the
heights reached by one "moon" per class). Integration: leapfrog (kick-drift-kick).

Level 1 (Hamiltonian). Second-order dynamics in a learned space; all forces are
gradients of potentials (gravity in head spaces, isothermal-sheet fields). Exactly
symplectic and reversible.

Level 2 (Engineered). Gravity as the token-mixing module of a transformer with
LayerNorm and an MLP; the honest head-to-head test against softmax attention.

## 3. Gravitational token mixing (GravMix)

H heads. Head h maps each token to a point in a small space (default 3-D) by a linear
projection, and to a mass m = softplus(linear(token)).

- "nbody": one body per token, mutual gravity. Output: acceleration (3 numbers per head).
- "restricted": token i is a massless test particle at x_i = P_x z_i in the field of
  masses at y_j = P_y z_j. Query/key asymmetry as in the restricted three-body problem.
- values: the masses also sit at v_j in extra dimensions where the test particle is at
  the origin. Distance r_ij^2 = |x_i - y_j|^2 + |v_j|^2, and the force along the extra
  axes is sum_j w_ij v_j. This is exact gravity in (d_head + d_value) dimensions, and it
  reproduces the "weighted sum of values" of attention (unnormalised, with a heavy-tailed
  distance kernel, and with |v_j| entering the distance).
- causal: body i feels j < i (j <= i for test particles), and they do not feel it. In
  celestial-mechanics terms this is a hierarchy of restricted problems.

## 4. First- and second-order networks

First order (standard residual network): x <- x + F(x). The update is proportional
to the force, as in overdamped (Aristotelian) motion.

Second order (Newtonian): v <- v + F_l(q), q <- q + v. For any force this map is
invertible (subtract the kick after undoing the drift) and has Jacobian determinant 1
(Liouville). It is the momentum ResNet of Sander et al. (2021) with gamma = 1, and a
special case of the leapfrog networks of Chang et al. (2018).

## 5. Fields of fixed masses as nonlinearities

A self-gravitating isothermal sheet (Spitzer 1942) has density proportional to
sech^2(z / z0) and field -2 pi G S tanh(z / z0) along its normal. K such sheets in a
d-dimensional space exert the force -W^T diag(c) tanh(W x + b) with c >= 0: a
one-hidden-layer tanh MLP with tied weights whose potential is convex. `SheetMLP` uses
this as a purely gravitational replacement for the MLP.

## 6. Checks that apply to every gravitational model

- The integrator: energy error and time reversal (tests/test_physics.py).
- Discretization: a Level 0 model is re-evaluated with a 4x smaller time step. If the
  accuracy holds, the trained system computes with the continuous dynamics and not
  with an artifact of the step size.
- Causality: changing future tokens must not change earlier outputs (tests/test_models.py).
