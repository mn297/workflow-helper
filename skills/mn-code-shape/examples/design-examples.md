# Worked design examples

All examples are illustrative, not verified project-specific code. Choose the
smallest example that addresses the question. Do not apply these as a mandate
for an architecture rewrite.

## 1. A force balance hidden by reflection

Before:

```python
for name in FIELDS:
    history[name][step] = getattr(data, name)
residual = sum(history[x][step] for x in LHS) - sum(history[x][step] for x in RHS)
```

After (one explicit snapshot, generic storage):

```python
qfrc_bias = data.qfrc_bias.copy()
qfrc_actuator = data.qfrc_actuator.copy()
qfrc_passive = data.qfrc_passive.copy()
qfrc_constraint = data.qfrc_constraint.copy()
qfrc_applied = data.qfrc_applied.copy()
# M_qacc and qfrc_xfrc computed above using the native APIs.
lhs = M_qacc + qfrc_bias
rhs = qfrc_actuator + qfrc_passive + qfrc_constraint + qfrc_applied + qfrc_xfrc
residual = lhs - rhs
```

Keep the explicit equation. A storage loop over this snapshot is fine. If the
existing code has preallocated storage, no new recorder class is necessary.
Do not silently change what old keys mean. See `mujoco_snapshot.py`.

## 2. A one-joint numerical trace

For a hinge with inertia 2 kg m², gravity term 4 Nm, motor torque 9 Nm and
viscous damping torque -1 Nm, no other forces:

```python
M = np.array([[2.0]])
G = np.array([4.0])
Cv = np.array([0.0])
tau_motor = np.array([9.0])
tau_damping = np.array([-1.0])
qacc = np.linalg.solve(M, tau_motor + tau_damping - Cv - G)
```

Acceleration = 2 rad/s². The left side is 2*2+4 = 8 Nm; right side is 9-1 = 8 Nm.
`G` here is a term on the left, not the actual gravity force on the right.
The executable `force_balance.py` checks this and an empty/no-force case.

## 3. Multi-rate control: make the hold explicit

Before: `controller.step()` hides inference, action transform, PD and physics.
After, if those operations already have meaningful boundaries:

```python
for step in range(n_steps):
    if step % decimation == 0:
        target = policy_target(observation)
    tau_pd = Kp * (target - q_joint) - Kd * dq_joint
    # map/clip command according to actual actuator contract
    # forward dynamics, read current state, integrate
```

This is scheduling pseudocode; observation and joint state must be refreshed at
the correct points. At 50 Hz and 500 Hz, target updates occur on steps 0, 10,
20, while the PD request changes every step. Do not introduce threads just to
make two conceptual rates visible.

## 4. Candidate geometry and selection

```python
poses = grasp_candidates(brick_pos, brick_quat, grasp)
selected = easiest(model, data, poses)
if selected is None:
    return None
```

The geometry generates alternatives in one documented frame; the chooser reads
robot state, filters infeasible alternatives, and scores the remainder using a
meaningful metric. If one candidate needs 0.4 rad and another 0.2 rad but the
latter violates a joint limit, the first wins. Do not invent weights to trade
away a hard limit. This preserves the original skill's geometry example.

## 5. Avoid a wrapper that only renames an API

`compose_pose = mju_mulPose` does not improve a reader's understanding. Call
`mju_mulPose` directly with the frame convention documented. A wrapper may be
worthwhile if it converts quaternion order, enforces frame direction, or
isolates an otherwise mutating query with scratch state. Name that reason.

## 6. A fake controller whose callbacks race

Before: each ROS callback acts the moment the executor runs it, and the step
takes the whole state record.

```python
class FakeJtc:
    def on_trajectory(self, msg):      # starts the trajectory at once
        self.follower.start(parse(msg), self.t, self.reference)
    def on_reference(self, pose):      # stops it at once
        self.follower.stop()
    def update(self, state):           # ArmState; reads only t, q, dq
        ...

ros.arm.jtc.follower.stop()            # a caller four dots away
```

When a trajectory and a Cartesian reference arrive in one step, the order in
which the subscriptions were created decides which one wins.

After: callbacks record what arrived; the core decides at one sim time, in
one stated order, and owns its follower.

```python
class Jtc:                             # core: no rclpy, stepped in tests
    def request(self, kind, payload=None):
        self.inbox.append((kind, payload))
    def hold(self):                    # the verb callers use
        self.request("hold")
    def update(self, t, q, dq) -> Step:
        # Stated order: holds and preemptions first, then the newest trajectory.
        ...
        return Step(reference, joint_goal, goal_outcomes)

class JtcNode:                         # shell: subscriptions, action, publisher
    def on_trajectory(self, msg):
        self.jtc.request("trajectory", parse(msg))
    def on_reference(self, msg):
        self.jtc.request("preempt", "a Cartesian reference")
```

These are illustrative signatures. The stated order is a design choice: write
it down, and test it with both inputs in one step. A fake with one input and
one writer does not need the inbox; act in the callback.
