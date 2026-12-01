# Estimates, covariances and pseudoinverses

Notation for measured and estimated quantities, and what to state
when a derivation inverts a map.

## Signal variants

Keep one base letter for one physical quantity. Mark the variant:

| Symbol | Meaning |
|---|---|
| ${}^{A}F$ | Physical force |
| ${}^{A}F_\text{ext}$ | External force |
| ${}^{A}F_\text{meas}$ | Measured force |
| ${}^{A}\hat F$ | Estimated force |
| ${}^{A}M_{\text{meas},P}$ | Measured moment about $P$ |
| ${}^{A}\hat M_P$ | Estimated moment about $P$ |

A hat never means normalization. Write $F/\lVert F\rVert$.

New axes do not make a new estimate:

$$
{}^{A}\hat F={}^{A}R_B\,{}^{B}\hat F
$$

## Covariances

$$
{}^{A}\Sigma_F
=
{}^{A}R_B\,{}^{B}\Sigma_F\,({}^{A}R_B)^\top
$$

Shape: $(3\times3)(3\times3)(3\times3)=3\times3$.

This assumes a known, deterministic rotation.

A wrench covariance carries a frame and a reference point when either
can vary.

Weight a residual with the stated covariance. Do not name a whitening
matrix only to hide $\Sigma^{-1/2}$.

## Inverses and pseudoinverses

Put the actual matrix inside the operator.

Bad:

$$
A=({}^{W}J_{v,C})^\top,\qquad \hat F=A^+\tau_\text{ext}
$$

Good:

$$
{}^{W}\hat F
=
\left(({}^{W}J_{v,C})^\top\right)^+\tau_\text{ext}
$$

Shape: $(3\times n)(n\times1)=3\times1$.

This force-only model assumes zero external moment about $C$.

For an inverse, state when it exists. For a pseudoinverse, state:

- The quantity that it estimates.
- The components that are observable.
- The minimum-norm or weighting convention.
- What happens at rank deficiency.

## Mixed units

Raw singular values, condition numbers and Euclidean norms of a matrix
that mixes translation and rotation depend on the chosen units. State
the weighting or the characteristic length $\ell$ before drawing a
physical conclusion from them.
