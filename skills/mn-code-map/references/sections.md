# The sections of a code map page

Each section below says what it is for, what goes into it, and an example from
the first code map, `experiments/mission-2-newton-trees/docs/code-map/index.html`
in `~/tree_perception` (the `ntree` package, 2026-10-15). The examples show the
density to aim for. They are not a template to copy word for word.

## 1. Title, summary, commit line, first command

The reader needs to know what the code is for and how to run it before any
detail. Write one short paragraph on the core idea in the project's words, then
one copy-paste block with the cheapest run. Put the pinned commit under it.

> A world writes an episode log. An episode has two parts. The measured part
> holds what a real robot logs. The privileged part holds the simulator's
> truth. The twin and the fit read only the measured part.
>
> `pixi run python -m ntree arm-probe-static` (7 s)
>
> The map follows the code at commit `9800a62`.

If one kind of data matters more than the others (here: measured versus
privileged), give it one color and keep that color on every section of the
page. Explain the colors once, in a small legend under the summary.

## 2. One flow from the command to the outputs

One diagram, drawn from the trace of a real run, plus a table of its arrows.
The diagram gives the shape. The table gives what moves along each arrow and
where in the code it moves. Keep stage names generic enough to cover every
lane (world, sensors, twin, fit, eval, outputs) so that one diagram serves all
experiments.

Columns of the arrow table: arrow (from, to), what it carries (names, shapes,
units), the function that sends it, and `file:line`.

> | Arrow | Carries | Sent by | Where |
> |---|---|---|---|
> | measured → twin | `F_bar`, `M_bar_g` into `add_test`; `y` (1, K+1, 3) m and `info` (1, K+1, 3, 3) 1/m² into `set_observations` | `arm_probe.run` | `arm_probe.py:301-309` |
> | twin → fit | (L, L_track, L_smooth) and dL/dθ (n,) | `ProbeFit.loss_and_grad` | `probe_fit.py:815` |

End the section with the rule that a test enforces, if one exists
(`tests/test_contracts.py`: the twin and the fit never name the privileged part).

## 3. Where is the thing that does X

A lookup table. Each row is a question a reader will ask while reading the
code, and the place that answers it. Choose the rows from the questions of
step 6 in SKILL.md and from the places you had to search for during the trace.

> | I want to find... | Look at |
> |---|---|
> | where the loss is computed | `obs_point_sse_kernel` (`probe_fit.py:221`) and `total_loss_kernel` (`joint_fit.py:160`), launched by `ProbeFit._forward` |
> | what writes the run folder | `runs.open_run` (`runs.py:66`) |
> | which optimizer runs | `fit.lbfgs` (`fit.py:81`), driven by the experiment's `objective` |

## 4. One lane per experiment or entry point

One row per experiment, one column per stage of the flow. Each cell names the
function and states the facts of that lane with numbers: the bodies, the force,
the noise, the number of unknowns. This is "Life of a URL Request" for every
entry point at once. Say which lanes skip a stage, and why.

> Arm probe (`arm-probe`). World: `worlds.arm_world.run_tests`, the FR3 and all
> 97 bodies of walnut_1 in MuJoCo, pushes the twig of stem 6 up, down, away and
> back until its observer reads 25 N. Sensors: `sensors.arm_camera`, 2 mm per
> axis and frame over 30 frames. Twin and fit: `ProbeFit`, held pose only;
> `fit.lbfgs` with 60 evaluations on 4 unknowns.

## 5. The conditions of every preset

A table of every named config: its kind, only the fields that differ from the
kind's defaults, and the measured cost of one run. "Not measured" is an honest
cell. A cost from an older version of the code says which version.

> | Preset | Kind | Differs from the kind | Cost of one run |
> |---|---|---|---|
> | `arm-probe-static` | ArmProbe | `arm=static` | 7 s |
> | `branch-probe-noise0` | BranchProbe | `noise_mm=0` | not measured with the stop rule |

## 6. Invariants and where they break

The rules the design depends on, and every place the code breaks them. State
each rule in one sentence, often as an absence. Then list each break with the
file and line, what crosses the line, and why it matters. This section found
the most real problems in the first code map, so search for breaks on purpose:
grep for the names of the protected data in the code that must not read it.

> Rule: the estimator never reads the truth.
>
> | Where | What crosses | Why it matters |
> |---|---|---|
> | `grasp_local` in `arm_world.py` | the true pose of body 85 in the base window | the fit's grasp point comes from the truth |
> | `loss_scale` in the branch probe | SSE_still from the noiseless true rows | the loss is scaled by the truth |

## 7. Numbers from the runs

Real numbers that show what the code does: before and after a fit, the cost,
the noise floor. Each table names the run folder or file it reads, so the
reader can open it. Do not round a number past what the run file shows, and do
not take a number from a report when the run file exists.

> From `runs/2026-10-15-arm/summary.json`: zone errors +1.024, +1.114, +1.188 at
> the prior and -0.022, +0.042, +0.012 at the end (RMS 1.11 to 0.028); the fit
> took 0.71 s of a 43.8 s run.

## 8. Gaps against the target shape

Where the code still differs from the design the owner wants, one row each:
what the design says, what the code does, and the cost of closing the gap.
A diagram is fine here if one gap is about who calls whom (the ntree page drew
the world that runs the true tree on the twin's own object).

## 9. Files read

The files this page was built from, at the pinned commit, as one compact list.
A reader who finds a wrong claim can see which file the writer read, and
`verify_page.py --stale` can list the ones that changed since.
