# Spatial maps

Equations that extend "Spatial consistency" in `SKILL.md`: rotations,
wrench shifts in block form, Jacobian columns, derivatives and dynamics.
The labels follow the symbol patterns there.

## Frame changes

Inverse and composition of rotations:

$$
{}^{B}R_A=({}^{A}R_B)^\top
$$

$$
{}^{A}R_D={}^{A}R_B\,{}^{B}R_D
$$

Displacements rotate without translation:

$$
{}^{A}(p_Q-p_P)={}^{A}R_B\,{}^{B}(p_Q-p_P)
$$

Only a position needs the origin offset ${}^{A}p_B$. Never add it to
a force, moment, velocity, axis direction or displacement.

A change of axes and a change of reference point are separate
operations. When a step needs both, show both.

## Wrench shift in block form

With force-first stacking:

$$
{}^{A}w_Q
=
\begin{bmatrix}
I_3 & 0\\
[{}^{A}(p_P-p_Q)]_\times & I_3
\end{bmatrix}
{}^{A}w_P
$$

Shape: $(6\times6)(6\times1)=6\times1$.

Write the block matrix. Do not hide it behind a transport letter $T$.

## Jacobians

With linear-first stacking:

$$
\begin{bmatrix}
{}^{A}v_P\\
{}^{A}\omega
\end{bmatrix}
=
\begin{bmatrix}
{}^{A}J_{v,P}\\
{}^{A}J_{\omega,P}
\end{bmatrix}
\dot q
=
{}^{A}J_P\,\dot q
$$

Shape: $(6\times n)(n\times1)=6\times1$.

Column $i$, by joint type:

| Joint $i$ | Linear column | Angular column |
|---|---|---|
| Upstream revolute | ${}^{A}(a_i\times(p_P-p_{O_i}))$ | ${}^{A}a_i$ |
| Upstream prismatic | ${}^{A}a_i$ | $0_{3\times1}$ |
| Does not move the body carrying $P$ | $0_{3\times1}$ | $0_{3\times1}$ |

A zero linear column of an upstream revolute joint means that $P$ lies
on the joint axis. The angular column is still ${}^{A}a_i$.

For $P$ and $Q$ fixed to the same rigid body:

$$
{}^{A}J_{v,Q}
=
{}^{A}J_{v,P}-
[{}^{A}(p_Q-p_P)]_\times\,{}^{A}J_{\omega,P}
$$

$$
{}^{A}J_{\omega,Q}={}^{A}J_{\omega,P}
$$

Do not move the wrench to a new point without moving the linear
Jacobian to the same point.

## Invariance of generalized force

$$
({}^{A}J_P)^\top{}^{A}w_P
=
({}^{B}J_Q)^\top{}^{B}w_Q
$$

This holds when both Jacobians describe the same rigid body and both
wrenches represent the same physical loading.

## Time derivatives

The expression frame is not always the frame relative to which motion
is measured. State the motion frame. When the page uses more than one,
label it on the symbol: ${}^{A}\omega_{A/W}$.

In the derivative identity of `SKILL.md`:

- The left side is the derivative taken relative to $\{W\}$, then
  expressed in $\{A\}$.
- The first term on the right is the derivative of the coordinates
  in $\{A\}$.

The two differ in general when $\{A\}$ rotates.

## Dynamics

$$
H(q)\ddot q+C(q,\dot q)\dot q+g(q)
=
\tau_\text{act}+\tau_\text{ext}
$$

State the sign convention and every omitted term, such as friction,
damping or actuator dynamics. Measured, commanded and actual actuator
torque are three different signals.

Write generalized momentum as $H(q)\dot q$. Give it a letter only when
it is measured, estimated or published, and check that letter against
position $p$.
