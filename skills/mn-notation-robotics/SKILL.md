---
name: mn-notation-robotics
disable-model-invocation: true
description: >
  Math notation for robotics docs, derivations and code comments.
  Every spatial vector shows its expression frame (left superscript)
  and, when point-dependent, its reference point (subscript).
  Every letter has one meaning on the page.
  No letter merely hides an intermediate expression.
  Use it to write or rewrite kinematics, Jacobians, wrenches,
  force-torque sensor maps, dynamics, observers or estimators.
  Also use it for a derivation that reads hard.
  User phrases: "notation confusing", "which frame", "about which point",
  "do not invent variables", "coherent notation", "standard notation".
  For a whole paper rewrite, use mn-paper-rewrite and apply this
  notation inside it.
---

# Robotics notation

The reader always sees which axes a spatial quantity is written in
and, where applicable, which point it refers to.

The reader never meets a letter that only hides an expression.
One page, one meaning per letter.

## References

Read the one that the document needs:

- [Spatial maps](references/spatial-maps.md): use for rotations, wrench
  shifts, Jacobian columns, time derivatives and the dynamics equation.
- [Estimates, covariances and pseudoinverses](references/estimation.md):
  use for sensor maps, observers, estimators and any inverted map.

## Rules

1. **No placeholder letters.** Do not name an intermediate to shorten
   the algebra. Bad examples: $A=J^\top$, $P$ or $N$ (projection),
   $G$ (Gram matrix), $T$ (transport), $\rho$, $e_r$, $F_r$
   (rotated coordinates).

   Write the real expression, or use a standard operator:
   $(J^\top)^+$, $[v]_\times$, $J^{-\top}$, $R^\top v$.

   A new symbol is allowed for a physical quantity, a measured or
   estimated signal, a value that the code publishes, or an established
   mathematical object with independent meaning (covariance, likelihood,
   objective function). Repetition alone is not sufficient.

2. **Frame on the left, point on the right**
   (Craig, *Introduction to Robotics*).
   ${}^{A}M_P$ is the moment about $P$, expressed in $\{A\}$ axes.
   Forces, angular velocities and axis directions have no reference point.
   Rotated coordinates are the same vector in different axes,
   ${}^{1}F$, never a new letter.
   Distinguish the expression frame from the frame relative to which
   motion is measured.

3. **One meaning per letter** across the whole page.
   Check the watchlist before choosing a letter.
   Frame labels, point labels, indices and mathematical operators
   occupy distinct syntactic roles.
   $\{B\}$ and $B$ may denote a sensor frame and its origin.

4. **Match frames, points, units and stacking.**
   A Jacobian and wrench must use the same axes, reference point
   and linear/angular stacking order.
   Use linear-first and force-first unless explicitly stated otherwise.
   State this rule in the document.
   Declare force signs and whether a wrench acts on the robot
   or the environment.
   State whether sensor readings are raw, compensated or estimated,
   and whether joints are revolute, prismatic or mixed.

5. **Joint-space vectors carry no spatial labels.**
   $q$, $\dot q$, $\ddot q$ and $\tau$ have no frame or point.
   Name variants with text subscripts of one family:
   $\tau_\text{ext}$, $\tau_\text{mob}$, $\tau_\text{err}$,
   $\tau_\text{res}$.
   Pick a joint with a second subscript: $\tau_{\text{ext},4}$.
   For mixed joints, $\tau$ denotes generalized force.

6. **Say what a condition means physically.**
   After ${}^{W}M_C=0$ with ${}^{W}F\ne0$, write
   "the line of action of the force passes through $C$".
   After a zero linear Jacobian column of an upstream revolute
   joint, explain which point lies on which axis.
   After a rank deficiency, explain which quantities are unobservable.
   After a null-space condition, explain which motions or wrenches
   leave the measured quantity unchanged.
   A minimum-norm estimate is not necessarily a uniquely identifiable
   physical quantity.

7. **Units belong inside math or in table headers.**
   Write $12\ \mathrm{N}$, not "$12$ N".
   For mixed-unit quantities, give the units of each block.
   State the scaling or weighting when interpreting singular values,
   condition numbers or norms of mixed-unit matrices.

8. **Use model numbers, not letters, for constants used once.**
   Write the MJCF offset $(0.218,0,0.057)$ in the chain, with its
   frame and unit.
   Define a letter only for a recurring physical quantity, such as
   $\ell$ for the distance from the joint 5 axis to the tool point.

9. **The notation table comes first.**
   Frames, points, symbol patterns, joint-space vectors, other symbols.
   Each quantity row gives its shape, unit and meaning.
   Include only symbols used in the document.

10. **Give shapes at each new map:**
    $(6\times3)(3\times1)=6\times1$.
    Do not repeat identical shapes at every algebraic step.
    Dimensions alone do not establish physical consistency.

## Symbol patterns

| Pattern | Shape | Unit | Meaning |
|---|---|---|---|
| $\{A\}$ | — | — | Frame: $\{W\}$ world, $\{1\}\ldots\{6\}$ links, $\{B\}$ sensor, $\{G\}$ gripper |
| $C$, $B$, $O_i$, $P$, $Q$ | — | — | Points. $B$ is the origin of $\{B\}$. $O_i$ lies on joint axis $i$. $P$, $Q$ are arbitrary points. |
| ${}^{A}v$ | $3\times1$ | by quantity | Vector expressed in $\{A\}$ axes |
| ${}^{A}p_P$ | $3\times1$ | m | Position of $P$ from the origin of $\{A\}$ |
| ${}^{A}(p_Q-p_P)$ | $3\times1$ | m | Displacement from $P$ to $Q$, expressed in $\{A\}$ |
| ${}^{A}v_P$ | $3\times1$ | m/s | Linear velocity of point $P$ |
| ${}^{A}\omega$ | $3\times1$ | rad/s | Angular velocity of the stated body |
| ${}^{A}\omega_{B/W}$ | $3\times1$ | rad/s | Angular velocity of $\{B\}$ relative to $\{W\}$, expressed in $\{A\}$ |
| ${}^{A}F$ | $3\times1$ | N | Force |
| ${}^{A}M_P$ | $3\times1$ | N·m | Moment about $P$ |
| ${}^{A}w_P=({}^{A}F,{}^{A}M_P)$ | $6\times1$ | N, N·m | Wrench about $P$, force first |
| ${}^{A}R_B$ | $3\times3$ | — | Rotation mapping $\{B\}$ coordinates into $\{A\}$ |
| ${}^{A}a_i$ | $3\times1$ | — | Unit direction of joint axis $i$ |
| ${}^{A}J_{v,P}$ | $3\times n$ | by joint | Linear Jacobian of point $P$ |
| ${}^{A}J_{\omega,P}$ | $3\times n$ | by joint | Angular Jacobian of the body carrying $P$ |
| ${}^{A}J_P$ | $6\times n$ | by block | Stacked linear and angular Jacobian |
| ${}^{A}M_{P,x}$ | scalar | N·m | x component of ${}^{A}M_P$ |
| ${}^{A}\hat F$ | $3\times1$ | N | Estimated force |
| ${}^{A}F_\text{meas}$ | $3\times1$ | N | Measured force |
| ${}^{A}\Sigma_F$ | $3\times3$ | N² | Force covariance in $\{A\}$ |
| $[v]_\times$ | $3\times3$ | same as $v$ | Cross-product matrix |
| $X^+$, $\sigma_k(X)$ | shape of $X^\top$, scalar | by $X$ | Pseudoinverse and singular value $k$ |

A frame label in front of a bracket applies to every vector inside:
${}^{W}(a_i\times(p_C-p_{O_i}))$.

## Spatial consistency

Changing axes does not change the physical vector or reference point:

$$
{}^{A}F={}^{A}R_B\,{}^{B}F
$$

$$
{}^{A}M_P={}^{A}R_B\,{}^{B}M_P
$$

Positions require translation; displacements do not:

$$
{}^{A}p_P={}^{A}p_B+{}^{A}R_B\,{}^{B}p_P
$$

Changing the wrench reference point changes the moment, not the force:

$$
{}^{A}M_Q
=
{}^{A}M_P+
{}^{A}(p_P-p_Q)\times{}^{A}F
$$

The lever arm runs from the new reference point to the old one.

For points fixed to the same rigid body:

$$
{}^{A}v_Q
=
{}^{A}v_P+
{}^{A}(\omega\times(p_Q-p_P))
$$

The Jacobian-wrench map is:

$$
\tau_\text{ext}
=
({}^{A}J_{v,P})^\top{}^{A}F+
({}^{A}J_{\omega,P})^\top{}^{A}M_P
=
({}^{A}J_P)^\top{}^{A}w_P
$$

Shape: $(n\times6)(6\times1)=n\times1$.

Check virtual power:

$$
\dot q^\top\tau_\text{ext}
=
({}^{A}v_P)^\top{}^{A}F+
({}^{A}\omega)^\top{}^{A}M_P
$$

Consistent changes of axes and reference point preserve generalized
force and virtual power.

Do not confuse the derivative of rotating coordinates with the
coordinates of a physical vector derivative:

$$
{}^{A}\left(\frac{dF}{dt}\right)_W
=
\frac{d}{dt}({}^{A}F)
+
{}^{A}\omega_{A/W}\times{}^{A}F
$$

Apply the product rule to configuration-dependent rotations
and Jacobians.

## Standard letters

| Quantity | Letter |
|---|---|
| Joint-space mass matrix | $H(q)$ (Featherstone) |
| Coriolis matrix, gravity generalized force | $C(q,\dot q)$, $g(q)$ (Siciliano) |
| Gravity acceleration | ${}^{W}g_0$ |
| Joint axis direction | $a_i$, not $z_i$ |
| Linear and angular Jacobian | $J_v$, $J_\omega$, not $J_p$ |
| Cosine and sine | $c_i$, $s_i$, $c_{234}$ |
| Covariance | $\Sigma$ |
| Particle weights | $\pi_j$ |
| Physical length | $\ell$ |
| Chi-square statistic or misfit | $\chi^2_\text{det}$, $\chi^2_j$ |

Define trigonometric shorthand once. Do not use $c$ or $s$
for another quantity on the page.

## Collision watchlist

- $M$: moment and mass matrix. Use $H(q)$ for mass matrix.
- $L$: length and Cholesky factor. Use $\ell$ for length and
  $\Sigma^{-1/2}$ for symmetric whitening.
- $r$: observer residual and lever arm. Write $p_P-p_{O_i}$.
- $p$: position, momentum and probability.
  Write $H(q)\dot q$ in full unless momentum has independent meaning.
- $C$: Coriolis, cone matrix and contact point.
  Write cone edges as ${}^{W}d_{j,m}$.
  The contact point and Coriolis matrix have distinct syntactic roles.
- $S$: sensor frame and covariance.
  Name the sensor frame by its device, such as $\{B\}$.
- $w$: wrench and filter weights. Use $\pi_j$ for weights.
- $\pi$: particle weights and the constant. Write angles in degrees.
- $R$: rotation and measurement covariance.
  Use $\Sigma_\text{meas}$ for covariance.
- $J$: Jacobian and optimization objective.
  Keep $J$ for Jacobians.
- $\beta$, $\sigma$, $d$, $f$, $T$: check before reuse.
- $\mathrm{N}$: unit newton. Do not use $N$ as a mathematical symbol.

## Steps to rewrite a doc

1. **List the symbols.** Identify collisions, undefined letters,
   placeholders and missing spatial labels.
2. **Name the frames and points.** Identify frame origins and
   motion reference frames. Fill the notation section first.
3. **Rewrite section by section.** Replace placeholders with their
   expressions. Label spatial quantities. State physical assumptions
   and interpretations. Preserve signs, units and model conventions.
4. **Check the maps.** Verify frames, points, dimensions, units,
   stacking, rotation directions and cross-product signs.
   State rank and identifiability assumptions for inverses
   and pseudoinverses.
5. **Sweep.** Search with `rg` for obsolete symbols.
   Inspect matches in context. No obsolete mathematical uses remain.
6. **Recompute the numbers.** A notation change must not change
   a value. Rerun the source (such as `mj_jac` and NumPy).
   Test closed forms at random valid poses and relevant singular poses.
   Check frame and reference-point invariance, virtual power,
   and the zero-force and pure-moment cases. Report the tolerances.
7. **Check math syntax.** Every brace and environment is balanced.
   When Node.js and KaTeX are available, parse the math.
8. **Report verification limits.** If the model, source or tools
   are unavailable, perform symbolic checks and state which tests
   were not run. Never claim an unexecuted test passed.
   Separate mathematical corrections from notation changes.

## GitHub math

- Left superscript: `{}^{W}F`.
- Norm: `\lVert x \rVert`. Absolute value: `\lvert x \rvert`. Never raw vertical bars inside a table.
- A `|` in a table cell outside math is `\|`.
- Descriptive subscripts: `\text{ext}`.
- Units: `\mathrm{N}`, `\mathrm{N{\cdot}m}`.
- No `\,` inside `\text{}`. Write `N·m`.
- Use `45^\circ`, not `45°`, inside math.
- End a display block, then start the next sentence in a new paragraph.
