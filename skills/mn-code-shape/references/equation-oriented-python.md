# Equation-oriented Python

Read this for mathematical, robotics, simulation and estimation code where the
reader wants to inspect the computation rather than just consume a result.

## Design the reader's path

1. State the governing equation, dimensions, signs and assumptions.
2. Show the actual caller and execution order.
3. Identify inputs, native outputs, derived terms, totals and diagnostics.
4. Put the calculation beside the equation and preserve the library's names.
5. Show where the value goes and how to verify it.

For a significant field, a useful reference entry is:

| Name | Definition | Shape / axes | Unit / frame | Producer | Consumer |
|---|---|---|---|---|---|
| `qfrc_bias` | `Cv + G` | `(nv,)`, DOF order | N or Nm | forward velocity stage | equation left side |
| `qfrc_actuator` | mapped actuator force, with applicable limits | `(nv,)`, DOF order | N or Nm | forward actuation | equation right side |

Add sample time and ownership where relevant. Do not demand this table for
obvious local variables.

## Keep the arithmetic local

```python
# Rigid-body dynamics: M @ dv + Cv + G = tau_total
bias = Cv + G
net_force = tau_motor + tau_passive + tau_contact + tau_external - bias
dv = np.linalg.solve(M, net_force)
```

`M` is a square inertia matrix; all force terms share the generalized velocity
basis. `Cv` is a vector, not the matrix `C`. Use a solve, not an explicit matrix
inverse, if computing acceleration. In a simulator use its native factorization
when available rather than redoing the solve just to record the result.

Avoid replacing the sum with `sum(fields[name] for name in FORCE_TERMS)` in the
physics layer. It obscures which signs and terms make up the equation. A generic
loop is appropriate when saving identical kinds of data to history or plotting.

## Choose a boundary only when it helps

```python
snapshot = read_dynamics(model, data, scratch)
recorder.read(data.time, snapshot)
```

The first call needs physics knowledge. The second needs storage knowledge.
Neither needs to know plot colors. This is a meaningful boundary even if both
functions live in the same file. Do not create a separate function for every
one-line assignment, a class for each force, or a registry for a fixed equation.
A dictionary with explicit keys can be adequate; a dataclass earns its place
when a stable schema or type contract matters at several call sites.

Prefer direct field access. For immutable snapshots copy arrays that alias live
simulator buffers, or let preallocated history own copies through assignment.
Avoid copying twice without a reason. Variable-length data such as contact rows
needs ragged storage or explicit offsets, not arbitrary padding without metadata.

## Tests should tell you something

- Reconstruction: compare a native total to its separately obtained terms.
- Independent reference: compare a simple pendulum to its analytical acceleration.
- Boundary case: zero velocity, no contacts, zero input, saturated actuator, etc.
- Regression: compare old/new trajectory, controller outputs and logged values
  at the same sample times using justified tolerances.
- Ownership: confirm extraction does not change live state or returned samples.

`Cv = bias - G; assert bias == Cv + G` checks reconstruction, not the correctness
of gravity. Do not call it independent validation. An absolute residual for mixed
translational and rotational DOFs is not a single physical unit; report by DOF
or group. Preserve the existing behavior unless a correction is separately agreed.
