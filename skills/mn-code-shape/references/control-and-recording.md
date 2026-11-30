# Multi-rate control and recording

## Trace the writer and reader

For each important signal identify producer, consumer, rate, hold/interpolation,
units, indexing and whether it is requested or realized.

Illustrative position-based policy with a 50 Hz outer loop and 500 Hz inner loop:

| Signal | Writer | Consumer | Rate |
|---|---|---|---|
| raw action | network | action transform | 50 Hz |
| desired joint position | action transform | PD controller | 50 Hz, held |
| PD request | PD controller | actuator command path | 500 Hz |
| actuator output | simulator | transmission | 500 Hz |
| generalized force | simulator | dynamics | 500 Hz |

Do not assume every policy outputs positions. It may output torques, velocities,
residuals, gains or another quantity. Inspect the inference and command code.

```python
for step in range(n_steps):
    if step % decimation == 0:
        target = policy.step(observation)  # verify action-to-target semantics

    tau_pd = Kp * (target - q_joint) - Kd * dq_joint
    data.ctrl[actuator_ids] = tau_pd  # only for verified direct torque motors

    mujoco.mj_forward(model, data)
    snapshot = read_dynamics(model, data, scratch)
    recorder.read(data.time, snapshot)
    finish(model, data)  # integrator appropriate for this model
```

This is pseudocode: obtain fresh `q_joint`, `dq_joint` and `observation` at the
right stage, preserve clipping, reorder indices, and preserve callbacks and
integrator semantics. The conceptual loops need not be OS threads. The target is
held, the torque is recomputed. For 20 ms and 2 ms the decimation is 10. For
noninteger rates use a time-based scheduler rather than rounding silently.

## Recording at the right instant

For a compatible MuJoCo split-step pipeline: update inputs, compute forward
dynamics, populate optional post-constraint wrenches, read the state and forces,
then integrate. After `mj_step`, integrated positions can be newer than cached
forces. Do not pretend the split is universally equivalent for every integrator,
callback, sensor configuration or custom pipeline; verify the actual trajectory.

Record policy-rate actions and targets with their own timestamps. If held
commands are logged at physics rate, identify them as held values. Record raw
PD requests before clipping if needed; `ctrl` is whatever the controller actually
writes, and `actuator_force` is the simulator output. Do not infer a pre-clip
request from a clipped command. Inspect actuator and DOF address arrays.

A snapshot reader must not advance the live simulator. Scratch calculations may
mutate scratch data, and callbacks may have global effects even on scratch data;
verify both. Keep body pose, wrench and contact sample times aligned. Store
copies rather than views if they must survive the next integration.

## Case study: B2-Z1 recorder

In the supplied `policy_record.py`, `run()` updates `view.target` through
`PolicyController.step()` at decimated intervals, invokes `view.apply_pd()`
every physics step, calls forward dynamics and records before integration.
The file describes 50 Hz/500 Hz and 18 actions; exact scaling, gains, clipping,
actuator count and ordering require the model and controller sources.

A minimal authorized refactor can preserve the loop, existing Recorder arrays,
Rerun entities and CLI. Move the force extraction portion of `Recorder.read()`
into one explicit snapshot function and call it from `read()`. Replace the
reflection-based qfrc reads with explicit assignments there; retain loops for
uniform storage. Do not redesign the entire recorder without permission.
