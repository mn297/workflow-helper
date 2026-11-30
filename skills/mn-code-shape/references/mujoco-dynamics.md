# MuJoCo dynamics: textbook to engine and back

This is a reading map, not an API contract for all versions. Inspect `mujoco.__version__`,
matching source and installed bindings before using a field or function.

## Governing equation

```text
M(q) @ dv + Cv + G = actuator + passive + direct_applied + body_applied + constraint
Cv = C(q, v) @ v
bias = Cv + G
constraint = J.T @ f
```

Here `q = qpos` (nq), `v = qvel` (nv), `dv = qacc` (nv). Quaternion configurations
can make nq != nv. Generalized velocity is not the componentwise derivative of
qpos. Generalized forces are dual to v: N for translation, Nm for rotation.
For a free joint, verify the documented translation and rotation bases and
reference point; do not assume all six coordinates are in the same frame.

## Bidirectional map

| Textbook / physical quantity | MuJoCo | Native or derived |
|---|---|---|
| M | qM / M internal storage, mj_fullM to expand | native, API version dependent |
| M @ dv | mj_mulM(model, data, out, data.qacc) | derived |
| Cv + G | qfrc_bias | native |
| G | bias at same q with v=0 | derived |
| Cv | qfrc_bias - G | derived, vector not C matrix |
| command u | ctrl | native input, actuator-dependent units |
| scalar actuator output p | actuator_force | native |
| transmission moment arms | actuator_moment | native, layout version dependent |
| generalized actuation | qfrc_actuator | native |
| spring | qfrc_spring | native if available |
| viscous damping | qfrc_damper | native if available |
| gravity compensation | qfrc_gravcomp | native if available |
| fluid force | qfrc_fluid | native if available |
| passive adhesion | qfrc_adhesion | native if available |
| total passive | qfrc_passive | native |
| direct generalized input | qfrc_applied | native input |
| Cartesian body wrench | xfrc_applied | native input, (nbody,6), force then torque |
| projected body wrench | qfrc_xfrc (local project name) | derived via mj_applyFT |
| constraint force | qfrc_constraint | native |
| constraint Jacobian J | efc_J | native, dense/sparse |
| constraint-space force f | efc_force | native, active rows |
| constraint type | efc_type | native |
| contact, frictionloss, limit, equality | selected J.T @ f rows | derived |
| net force before constraints | qfrc_smooth | native intermediate |
| smooth acceleration | qacc_smooth | native intermediate |
| actual acceleration | qacc | native output |
| required applied generalized force | qfrc_inverse | native inverse output |
| B @ dv | armature_qacc | derived, model-specific |
| RNE acceleration-inclusive result | rne_acc via mj_rne | derived, verify armature semantics |
| link-side torque estimate | tau_J (local project name) | derived, model-dependent |

Native fields are not all independent addends. In particular, never add the
passive total plus its components, or the constraint total plus its components.
Gravity compensation is distinct from the gravity bias and can be routed into
actuation. Passive callbacks, adhesion and model flags can change the passive
sum; verify the actual implementation rather than enforcing a universal sum.

## Actuation is not the policy action

For a simple joint motor, the transmission maps scalar motor output to a joint
torque. In general the actuator moment mapping is the transpose of the
actuator-by-DOF moment matrix applied to actuator_force. Account for sparse
storage, transmission, joint-level force limits, and any actuator-routed gravity
compensation. The native qfrc_actuator is authoritative for the force balance.
A floating base with no direct actuator transmission has no direct motor force;
its acceleration can still be driven by coupling and contact. Do not assume a
fixed `[zeros(6), tau]` layout without checking the model.

## Separate constraint forces

Use `mj_mulJacTVec` with a copy of active efc_force masked by efc_type. Check
contact (frictionless/pyramidal/elliptic), DOF/tendon frictionloss, joint/tendon
limits and equality. Report unknown types instead of silently discarding them.
Pyramidal row coefficients are not Cartesian forces. For a physical contact
wrench use `mj_contactForce` and convert the contact frame, sign and reference
point as appropriate. Joint viscous damping is passive; dry frictionloss is a
constraint. Ground friction is a contact constraint. Body `xfrc_applied` is
world-oriented force/torque at body COM `xipos`; use `mj_applyFT` to project.
Body `cfrc_ext`/`cfrc_int` are spatial wrench quantities with torque-first order
and MuJoCo's COM-based frame convention, not aliases of xfrc_applied. Check the
post-constraint computation and frames before comparing them or interpreting a
sensor reading.

## Forward and inverse

```python
smooth_expected = (
    qfrc_actuator + qfrc_passive + qfrc_applied + qfrc_xfrc - qfrc_bias
)
eom_residual = M_qacc - qfrc_smooth - qfrc_constraint
```

`M @ qacc_smooth = qfrc_smooth`; `M @ qacc = qfrc_smooth + qfrc_constraint`.
For standard continuous-time inverse dynamics:
`qfrc_inverse = M_qacc + bias - passive - inverse_constraint`. Compare with
actuation + direct input + projected body input, subject to solver convergence,
inverse-discrete settings and matching state/options. Run inverse on scratch
state and preserve live data. Copy needed inputs (including relevant mocap,
activation, plugin state, etc.) according to the actual model; copying only
qpos/qvel/qacc is not universal. Do not interpret inverse as motor-only torque.

For `G`, evaluate the bias with zero velocity on scratch at the same configuration;
consider a minimal RNE path if verified. Account for gravity flags and model
state. `bias - G` gives Cv for the standard rigid-body bias. Do not use a
velocity-dependent passive field to estimate C. A reconstruction check alone
cannot validate the G/Cv split.

## Armature and the link-side estimate

For simple diagonal reflected inertia, `M = M_links + B` and `B @ dv` is an
inertial term on the left. Verify joint and actuator armature contributions,
gear-squared reflection and RNE semantics against version and transmission.
The supplied recorder uses `tau_J = qfrc_actuator + qfrc_passive - B @ dv`.
Keep the name for compatibility, document assumptions and do not equate it with
a physical sensor without identifying the sensor location and passive/friction/
limit contributions. General transmissions may not admit diagonal B.

## What to verify before a refactor

- Native field availability, shapes and stage of computation.
- Actual actuator command semantics and actuator-to-DOF mapping.
- Gravity/Cv with an analytical small model, not only their sum.
- Smooth, constraint and EOM residuals with meaningful per-DOF units.
- Inverse/RNE comparisons only under verified assumptions.
- Live-state and callback isolation; sample alignment; old/new trajectory.

See `../examples/mujoco_snapshot.py` for a limited, explicit example and
`reading-guide.md` for engine/API sources. Preserve extra existing fields and
visualization; this guide is not a complete replacement for a project recorder.
