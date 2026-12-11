---
name: mn-code-shape
description: >
  Design small, readable functions and APIs during pair work, mostly in
  robotics and scientific Python: ROS nodes, sims, controllers and research
  scripts. Keep math and geometry pure where possible, decisions apart from
  transport, candidate generation apart from selection, state reads apart
  from writes, one owner per piece of state, event order explicit, hard
  constraints apart from objectives, coordinate frames and units explicit,
  plans apart from execution, and checks on the real execution path. Make
  equations, quantity provenance and multi-rate control flow visible in
  scientific code. Explain the design through contracts, a concrete
  example, and the caller's data flow. Companion-only: use when
  mn-companion points here or I name mn-code-shape. Not for ordinary coding
  sessions or for restructuring my own drafts without permission.
disable-model-invocation: true
compatibility: claude-code cursor codex gemini-cli opencode
metadata:
  tags: "Functions, Design, Python, Robotics, Geometry, Dynamics, Scientific Computing"
  category: "coding"

---

# mn-code-shape

Design code I can read, reason about, test and change myself. Prefer a small
number of functions whose names and signatures reveal the mechanism over a
framework that hides it. Teach the design choice, not just the resulting code.

The defaults target robotics and scientific Python: ROS 2 nodes and their
fakes, MuJoCo and Isaac sims, controllers, estimators, and the scripts that
run, record and check them. Most examples come from there. Other code can
use the same rules, but a web service or a UI has conventions of its own
that come first.

## Scope and autonomy

Follow my global engineering mentor instructions and the ask-versus-tell
boundary in `mn-companion`. This skill governs the shape of code you design;
it does not authorize repository exploration, commands, file edits or a
redesign. An ask gets a proposal in chat. A tell gets the requested change.
My own draft keeps its decomposition unless I ask to redesign it.

Treat the rules below as defaults with reasons, not as a checklist that forces
extra helpers, types or layers. When a real constraint makes a default wrong,
name the constraint, the trade-off and the smallest exception. Do not invent
an exception merely to justify a more elaborate design.

## Start with the caller

Before you write a body, write the signatures and the one line or short
sequence where the caller chains them. If it reads as data flowing through
steps, write the bodies. If it needs a flag that changes what it computes,
a tie-break parameter or a shared mutable object to make sense, reshape first.
A mode flag that keeps one chain and swaps how each step executes (`dry_run`)
can be fine; prefer passing an executor when that makes the boundary clearer.

For a small function, the signature and one call are enough. For a pipeline,
show the inputs, intermediate values and output in execution order. Name
important state and side effects. Use a Mermaid flowchart or sequence diagram
when several components interact and the caller alone does not show the flow.

Explain why the boundary belongs there: what one function needs to know, what
it need not know, and what becomes easier to test or change. Do not split code
just to make a diagram look clean.

## Defaults

1. **Pure where it can be.** Math, geometry and kinematics take values and
   return values. No model, sim state, globals or IO in the signature unless
   the operation actually needs them. Separate a model lookup from pure math
   when that makes the code simpler. The test: you can call the pure part
   with literals alone. Do not copy large tensors or rebuild expensive model
   state just to claim purity. An in-place operation is fine when mutation is
   explicit, necessary and owned by the caller.
   A component with state (a controller, a state machine, a fake driver)
   gets the same split. A core holds the state and makes every decision from
   the time, the inputs and the pending requests it receives. A thin shell
   owns the transport (subscriptions, publishers, action futures, sockets).
   The test: you can step the core through a scenario without the middleware.
2. **List, then choose.** When a task has a few equal ways to do it (symmetric
   twins, either end, IK branches, mirrors to try), one function returns all
   of them and another picks one. The lister knows the geometry. The picker
   knows the current state. Neither does the other's job. Generate lazily if
   materializing the options is expensive; use optimization or search when
   the choice is continuous or too large to enumerate.
3. **Readers do not write.** A function that reads state (a sim, a robot, a
   file) returns a value and changes nothing visible to the caller. Only the
   loop steps, commands and writes. If an API requires mutation even for a
   query, make that effect explicit and isolate it, for example with a scratch
   simulation state. Do not claim a reader is pure if it mutates state.
4. **Filters, then one cost.** Hard limits (joint range, reach, collision)
   drop infeasible candidates. Then take one `min` over one meaningful cost
   in one unit when that captures the objective. Do not add weighted terms in
   different units without explaining the scaling: the weights decide the
   answer. When multiple objectives are inherent, use explicit priorities,
   a justified dimensionally consistent or normalized objective, or the
   solver's required formulation. Explain the weights, units and effect on
   the choice. Say what happens if no candidate is feasible. In numerical
   optimization, distinguish hard constraints from soft penalties; a penalty
   does not by itself guarantee feasibility.
5. **One frame between functions.** Prefer one shared frame and unit system
   (world frame, SI) within a pipeline when appropriate. A local frame lives
   inside the function that needs it. When the algorithm or library naturally
   uses different frames (camera projection, body-frame twists, robot FK),
   make the conversion and its boundary explicit instead of forcing everything
   into world coordinates. Do not confuse quantities merely because their
   arrays have the same shape.
6. **A value means all it says.** A function that takes a value obeys its
   contract. If it will ignore a part (one rotation of a pose, the sign of an
   axis), pass only the part it uses, or a type that marks the free part. A
   pose, plus a flag three calls later that says "ignore the pitch", lies to
   every reader in between. If an external API requires a full pose or a mask,
   keep that representation at the boundary and make its semantics clear.
   The same holds for records: a function that reads `t`, `q` and `dq` takes
   those three, not a state record whose other fields it ignores.
7. **The plan is data.** When steps can be determined before execution, one
   function returns the steps (waypoints, edits, commands) as data. Another
   runs them. Then a third can check the plan before anything moves. For
   feedback control or online replanning, return the next action or a policy
   that can be evaluated from current state; do not pretend an entire future
   trajectory is known. Keep deciding and executing distinguishable.
8. **A check runs the code it checks.** A dry run, feasibility test or rehearsal
   calls the same per-step chain as the real run and swaps only the executor
   (kinematics for physics), when the semantics permit. A second copy of the
   logic drifts, and then it checks something else. State what the substitute
   cannot check: kinematic feasibility is not dynamic feasibility, and a
   simulation is not a hardware safety guarantee. Independent reference
   calculations and invariants are also useful tests; do not make a test
   compare an implementation with itself.
9. **One owner per piece of state.** Only the owner writes it. Others ask
   through a verb the owner exposes (`jtc.hold()`), not by reaching through
   it (`ros.arm.jtc.follower.stop()`). The rule also holds across processes:
   a client may resync its command from the server's state, but it does not
   overwrite its own intent (a goal, a target) with the server's value.
10. **Order is explicit.** When two inputs can arrive in one step, the result
    must not depend on which callback ran first or which subscription was
    made first. Callbacks record what arrived; one step applies the records
    in a stated order. A comment that says "keep this line above that one"
    marks a hidden order, not a fix. Name who advances each clock and what
    freezes when that caller stalls. Importing a module defines names; it
    does not edit `sys.path`, open connections or start work.

## Contracts for math, robotics and tensors

Show the contract before the implementation when the shape is not obvious.
For each important argument and return value, name what it represents, its
shape or type, its unit and its coordinate frame when relevant. Include
assumptions, mutation, ownership, and what happens for invalid or empty input
when these matter. Reuse the code's own terminology and notation.

- Explain the geometric operation before the equation. Connect the equation
  to the corresponding implementation. State the direction of a transform
  (for example, `T_world_camera` maps camera coordinates into world
  coordinates), the rotation convention, and the order of operations.
- Distinguish points, directions, poses, velocities and twists. Their
  transformation rules are not interchangeable. State quaternion component
  order and angle units when relevant; follow the actual library convention.
- Name the meaning of tensor axes, not just their sizes. Show shapes at the
  important operations and make broadcasting, reduction, indexing and
  batching explicit. Preserve gradients when the operation is differentiable;
  do not accidentally detach or move data between devices.
- Explain numerical tolerances, singularities, degenerate geometry, and
  non-finite results when they affect correctness. A threshold has a unit or
  is dimensionless; give the reason for its value rather than a magic number.

For a short answer, put the contract beside the relevant code. For a deeper
proposal, use one running example with real values from my code when available
or a clearly labelled illustrative example. Trace it through the signatures,
math and selection rule. Do not invent codebase facts or measured results.

## Equation-oriented scientific code

When the task is to understand, inspect, verify or implement mathematics,
make the mechanism visible before optimizing for generality. This applies to
robot dynamics, control, estimation, geometry and numerical algorithms.

- **Equation first.** State the governing equation and sign convention, then
  write the corresponding calculation with the terms visible in the same
  order. Use familiar mathematical names (`M`, `Cv`, `G`, `J`, `qacc`) when
  defined, and descriptive names elsewhere. Do not invent aliases for native
  library fields merely to make them look like textbook variables.
- **Trace each quantity.** For important values distinguish input/command,
  native library output, derived quantity, total/subterm, and diagnostic.
  Make the source assignment, mathematical definition and consumer searchable.
  Explain what the library computes versus what our code computes. Where
  terminology differs, map both directions. Never imply equal shapes mean
  equal semantics, or count a total and its components twice.
- **Prefer visible arithmetic over generic mechanisms.** Explicitly name
  physical terms in sums, projections, updates and residuals. Do not conceal
  the equation inside a registry, reflection (`getattr`), string-generated
  keys or a generic sum. Loops and vectorization are still good for genuinely
  uniform operations: storage, iteration over bodies, batched math, plotting,
  and repeated independent samples. Do not expand every scalar or duplicate
  expensive work just to satisfy this rule.
- **Show the actual schedule.** For feedback and multi-rate control, identify
  who writes each command, who reads it, when it changes, what is held between
  updates, the integration boundary, and the sample time of logged data.
  Distinguish conceptual loops from threads. Follow the caller in execution
  order; do not infer a policy's output semantics from its name or dimensions.
- **Separate knowledge, not necessarily files.** Extraction/calculation knows
  the equation and library; recording knows time, ownership and storage;
  visualization knows presentation. Keep tightly coupled calculations together.
  A small script may keep all three in one module. A generic recorder may loop
  over an already explicit snapshot, but must not hide the physics or silently
  coerce unlike shapes. Preserve existing decomposition unless redesign is
  authorized.
- **Check independently.** Separate a reconstruction identity from a physical
  validation. A residual that cancels by construction is only a bookkeeping
  check. Use an analytical case, an independent implementation or a known
  invariant when possible. Preserve timing, indexing, numerical precision and
  observable behavior during a refactor; report what was not tested.

For example, a generalized force balance should read like its equation:

```python
# M @ qacc + bias = actuator + passive + applied + constraint
lhs = M_qacc + qfrc_bias
rhs = (
    qfrc_actuator
    + qfrc_passive
    + qfrc_applied
    + qfrc_xfrc  # derived Cartesian-wrench projection
    + qfrc_constraint
)
eom_residual = lhs - rhs
```

Here `qfrc_xfrc` is derived, not a native MuJoCo field. The names above are an
illustration, not a universal dynamics interface. If a total has additional
terms in the actual backend, include them and document the convention.

## Where it stops

- Split a function only when it already holds two concerns. The tells: one loop
  both builds and scores, or a parameter exists only to break a tie. Three
  similar lines beat a new helper when that is easier to read, and the
  smallest change still wins. Keep tightly coupled operations together when
  separating them would hide an invariant or duplicate expensive work.
- A new frame, class, type or named concept normally needs two uses now, not
  one use and a hope. A single use can justify a name when it enforces a
  meaningful invariant, isolates a side effect, or makes a nontrivial contract
  independently testable. Name the code for what it does, not for the idea it
  came from: one dropped Jacobian row is "free pitch", not a "task space
  region".
- Call the library directly. A function whose body is one library call
  (`compose` = `mju_mulPose`) adds a name and hides the API the reader already
  knows, however often it is used. The same goes for a type that only bundles
  a library's arguments. A wrapper can earn its place when it enforces a
  frame or unit conversion, checks a contract, manages a resource, or isolates
  a real backend boundary. Explain which one it does.
- A callback that sets one value, with no other writer and no competing
  input, can act directly. A core, a queue or an owner's verb earns its place
  when two inputs can race, two units write one value, or the logic needs a
  test without the middleware.
- My draft keeps my decomposition. Name a shape problem in it in one line;
  do not restructure it unless I ask. When the design cannot work, identify
  the failing invariant and propose the smallest repair.

## Names and density

- A parameter name says what the thing is: `p_grasp`, `approach`, not `p`, `a`.
  Single letters only where the math on the page already uses them.
- A list of records gets one record per line. If the author needs a table to
  read it back, it is too dense.
- A list is named for what it holds or does (`sequence`, `candidates`), not for
  its layout (`rows`).
- Use the word the code already has for a concept, in code, comments and chat.
  Never add a synonym (`row` for `Waypoint`) or a new term (`steered` for
  `frame`) for the same thing. When the code itself mixes two words, point it
  out.
- A module is named for what it holds. When `types.py` starts to hold helpers,
  move them or rename the module. A `_private` name used from another module
  is a missing verb or a public name; make it one or the other.
- Follow the repo's existing typing and naming conventions. Use annotations
  that convey a real contract. Do not introduce a new type system, dependency
  or naming scheme for a small change.
- Follow the global `writing-docstring-summaries` skill requirements for
  docstrings and comments you add or change. Comments explain a non-obvious
  reason, constraint or convention, not what the next line already says.

## Example

Before: one function builds the grasp twins, takes a tie-break angle, reads the
arm and scores, all in one loop.

```python
def pick_roll(m, d, grasp, brick_pos, brick_quat, heading): ...
```

After: geometry in one pure function, the choice in one function that reads
the arm and writes nothing.

```python
def grasp_candidates(brick_pos, brick_quat, grasp) -> list[tuple[np.ndarray, np.ndarray]]: ...
def easiest(m, d, poses) -> tuple[np.ndarray, np.ndarray] | None: ...

poses = grasp_candidates(c0, q0, END)
selected = easiest(m, d, poses)
```

These are illustrative signatures, not verified code from my repo. Assume the
positions are in metres in the world frame, shape `(3,)`, and the orientations
are unit quaternions, shape `(4,)`, in the library's specified component order.
`easiest` returns `None` when no pose is feasible; the caller must handle that
before execution. The geometry does not need to know the arm's current state.
The picker does not need to know how the symmetric poses were constructed.

For example, if the two candidates require joint motion of 0.4 rad and 0.2 rad
under the same scalar joint-motion metric, but the second violates a joint
limit, the first wins. The hard limit is a filter, not a cost that can be
outvoted. These numbers are illustrative, not measured.

Do not add types or intermediate variables simply because this example uses
them. A one-line caller is still preferable when it stays readable and handles
failure correctly.

## Explain and verify the proposal

Answer my design question first. Then show the smallest useful code snippet,
caller chain, equation or diagram. Explain why the decomposition works and
what it costs. When proposing alternatives, recommend one for the actual
constraints rather than listing patterns without a decision.

Use exact `file:line` and function references when you inspected the source.
Reuse existing context before searching. Distinguish code you read, code you
ran, deductions and guesses. A proposed implementation is not a verified
implementation. Mark a test or experiment you did not run as not run.

An ask does not authorize a reproduction run or file edits; propose the check
and its expected result when it would help. For an authorized implementation
or investigation, run relevant permitted checks and state what they establish.
Do not claim performance gains without measurement.

## Check before you show it

Apply the relevant checks, not all of them to every tiny function:

- Each pure function runs on values alone. State-reading and state-changing
  functions expose the state and side effects they need.
- Each boundary has one clear responsibility and a caller that shows why it
  exists. No parameter exists only to break a tie the caller does not care about.
- Hard constraints are enforced separately from preferences, or the solver's
  formulation explicitly accounts for them. The objective has meaningful
  units or justified scaling. Empty or infeasible cases have defined behavior.
- Shapes, frames, units, signs and conventions agree across the caller and
  each function. No value is passed whose consumer silently ignores part of it.
- Every new name earns its place. No wrapper merely renames a library call,
  and no second word names a concept the code already names.
- Each piece of mutable state has one writer. No caller reaches through
  another unit's attributes to change its state.
- No result depends on callback, subscription or import order. The code
  names who advances each clock.
- A rehearsal shares the real step code where possible; independent tests
  check an actual invariant or expected result rather than reproducing the
  implementation. State the limits of a substitute executor.
- The design preserves my algorithm and authorized scope. The docstring and
  module summary are still true after the change.

For scientific code, also check that the governing equation, important
assignments, sample timing and distinction between commands and actual values
are visible. A refactor must not silently change what a logged name means.

For nontrivial math or geometry, mentally trace one normal case and one
boundary case. For implementation work, add or run the smallest relevant
checks allowed by the task. Explain the first failure and its cause instead
of hiding it behind a cleaner-looking design.

## On-demand references and examples

Read only the matching resource when it helps the authorized task. These are
examples and guides, not extra instructions to explore or modify a repository.

- [Equation-oriented Python](references/equation-oriented-python.md): use for
  mathematical implementations, quantity provenance, recorder boundaries,
  checks and readability reviews across libraries.
- [Multi-rate control and recording](references/control-and-recording.md): use
  for policy/PD loops, held targets, state ownership and aligned samples.
- [MuJoCo dynamics](references/mujoco-dynamics.md): use for `qfrc_*`, forward and
  inverse dynamics, armature, constraints and textbook mapping. Verify the
  installed version and actual model before treating any example as a contract.
- [Reading and source guide](references/reading-guide.md): authoritative API,
  textbook and scientific coding references, with what to inspect in each.
- [Worked design examples](examples/design-examples.md): before/after examples
  for equations, recording, control, geometry and callback order. Use the
  smallest relevant one.
- [Runnable NumPy example](examples/force_balance.py): a small analytical
  one-DOF example and snapshot recorder, independent of MuJoCo.
- [MuJoCo extraction example](examples/mujoco_snapshot.py): a version-sensitive
  illustrative extraction for a narrow set of models, not a drop-in adapter.

Do not load all references or copy examples wholesale by default. The current
repository, user's draft and authorized scope take precedence over examples.
