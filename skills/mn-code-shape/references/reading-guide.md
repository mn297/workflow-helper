# Reading and source guide

Read selectively. Prefer the installed version and primary sources. Links are
references, not permission to execute commands or explore a repository.

## Dynamics and numerical robotics

- [Modern Robotics, chapter 8](https://modernrobotics.northwestern.edu/chapters/chapter8/): start with the structure of manipulator dynamics, then Newton–Euler and forward/inverse dynamics. Map the book's mass, velocity-product and gravity terms to code.
- [Underactuated Robotics](https://underactuated.csail.mit.edu/): read the multibody dynamics and contact material for floating-base robots, actuation maps and constrained systems. Contrast the mathematical model with simulator-specific contact conventions.
- [MuJoCo computation](https://mujoco.readthedocs.io/en/stable/computation/): start with the general framework, then actuation, passive forces and constraints. Trace M, bias, applied forces and J^T f.
- [MuJoCo API functions](https://mujoco.readthedocs.io/en/stable/APIreference/APIfunctions.html) and [API types](https://mujoco.readthedocs.io/en/stable/APIreference/APItypes.html): look up field dimensions, input/output semantics and the `mj_mulM`, `mj_fullM`, `mj_rne`, `mj_applyFT`, `mj_mulJacTVec`, `mj_contactForce`, `mj_forward` and `mj_inverse` functions. Use the version selector.

## Read actual implementations

These links point at main for navigation. Switch to the tag/commit matching the
installed package before relying on details. Source paths may move.

- [engine_forward.c](https://github.com/google-deepmind/mujoco/blob/main/src/engine/engine_forward.c): search `mj_fwdVelocity`, `mj_fwdActuation`, `mj_fwdAcceleration`, `mj_fwdConstraint`; find where native force terms are assembled.
- [engine_passive.c](https://github.com/google-deepmind/mujoco/blob/main/src/engine/engine_passive.c): inspect how spring, damper, gravity compensation, fluid and other passive contributions are accumulated.
- [engine_inverse.c](https://github.com/google-deepmind/mujoco/blob/main/src/engine/engine_inverse.c): trace inverse dynamics and its constraint computation.
- [mjdata.h](https://github.com/google-deepmind/mujoco/blob/main/include/mujoco/mjdata.h): field declarations and computation stages.
- [MJX forward.py](https://github.com/google-deepmind/mujoco/blob/main/mjx/mujoco/mjx/_src/forward.py): mathematical Python/JAX implementation; compare visible sums and transformations. Do not assume numerical or feature parity with native engine.

## Scientific coding style

- [PEP 8](https://peps.python.org/pep-0008/): naming, whitespace and consistency. Follow project conventions when reasonable.
- [PEP 20](https://peps.python.org/pep-0020/): explicitness, simplicity and readability. Treat as principles, not a mandate to duplicate every line.
- [NumPy broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html): use to explain shape compatibility rather than rely on silent broadcasting.
- [NumPy linear solve](https://numpy.org/doc/stable/reference/generated/numpy.linalg.solve.html): prefer a solve to materializing an inverse for linear equations.

## How to investigate a field

1. Find its declaration and shape in the installed API.
2. Find where the engine writes it, and when that stage runs.
3. Find the actual controller or model inputs feeding it.
4. Identify sign, frame, units, indexing and whether it is a total or subterm.
5. Show the mathematical equation and the actual code assignment together.
6. Compare one analytical example and one real execution sample if authorized.

Cite exact source file/line and version when inspected. Mark uninspected links
as reading suggestions, not evidence of a project-specific implementation.
