---
name: mn-skeleton-exercise
disable-model-invocation: true
description: >
  Make a project exercise that onboards someone to a topic or drills a
  skillset by having them build a real system: a repo skeleton that builds and
  runs end to end on day one, with each stage an empty box behind a fixed
  contract, plus a brief, numbered requirements, one guide per stage with
  layered hints, and a fast check script. Modelled on the WATonomous ASD
  admission assignment (costmap, map memory, planner, control in Gazebo and
  Foxglove). Use when the user asks for an exercise, an assignment, an
  onboarding project, a practice project, a code skeleton or template to
  learn X, "something like the WATO assignment", or wants to internalize a
  skillset by building, not reading. Not fill-in-the-blanks: the learner
  designs the inside of each stage. For a chapter-by-chapter course use
  mn-grounded-primer. For a guided run of an existing tool use
  mn-how-without-llm-detailed-lesson. For coaching on code the user already
  writes use mn-hand-code or mn-companion.
compatibility: claude-code
metadata:
  tags: "Teaching, Exercise, Assignment, Skeleton, Onboarding, Practice"
  category: "teaching"
---

# mn-skeleton-exercise

A skeleton exercise is a repo that runs on day one and does nothing useful. The
learner makes it useful, one stage at a time. The data source, the viewer, the
build and the launch all work from the start. Each stage is a stub that compiles,
starts and returns or publishes nothing. The seams between stages are fixed: the
names, the types, the frames and the rates. The inside of each stage is the
learner's to design. The docs give the goal, the steps in words, suggested
values and a ladder of hints. They never give the body of the code the
exercise exists to teach.

Model: the WATonomous ASD admission assignment
(<https://wiki.watonomous.ca/admission_assignments/asd_admission_assignment/>).
A robot in Gazebo must drive to a clicked point. The learner writes four ROS 2
nodes: `costmap` turns `/lidar` into a local grid, `map_memory` fuses those
grids into `/map`, `planner` runs A* to `/path`, and `control` runs Pure Pursuit
to `/cmd_vel`. Each node is an empty `*Core` class (the logic) and a `*Node`
class (the ROS plumbing). A spoof node publishes the true pose, so localization
is out of scope. Each stage shows up in Foxglove as soon as it works.

## My background

Read `~/.config/skills/background.md` first if it exists. It says what the
learner, usually me, already knows. Hints start one step above that level.

## 1. Design rules

Each rule comes from what made the WATO assignment work, or from a gap it had
that cost turns.

1. **Runs on day one.** The skeleton builds, launches and shows the raw input
   in the viewer before the learner writes a line. A learner who fights the
   toolchain learns the toolchain, not the topic.
2. **Fix the seams, open the insides.** Fix every contract between stages:
   topic or function name, type, units, frame, rate. Leave each stage's inside
   empty: a class with only a constructor, and no method list. The learner
   picks the decomposition. The guide may suggest one, labelled a suggestion.
3. **Spoof what is out of scope.** When a stage needs an input that is not the
   lesson (localization, calibration, a dataset loader), ship a working
   stand-in and name it in the brief: "odometry is ground truth; real robots
   estimate it".
4. **Every stage shows something.** Each stage ends in an artifact the learner
   can see (a viewer layer, a plot, a printed table) and a checkpoint command
   with its healthy output. A later stage consumes an earlier stage's artifact,
   so progress compounds.
5. **One number, one place.** Each parameter lives once: in the skeleton's
   config file, with the same value in the requirements table. The WATO page
   gave 1.5 m and 5 m for the same threshold.
6. **Every name verified.** Each topic, frame, path and command in the docs
   exists in the running skeleton. The WATO sample stamped `"map"`, a frame the
   simulator never publishes; the real world frame was `sim_world`.
7. **Every learner action has a how-to.** If the learner must produce an input
   (click a goal, send a request, record a sample), say exactly how. The WATO
   page never said how to publish `/goal_point`.
8. **A fast loop.** One script builds and checks in under about 10 s, per
   stage or for all stages. The slow, real build (Docker, CI) stays for the
   final run, and the README says when to use it.
9. **Warm-up in the real file.** Stage 0 is a hello-world inside the first
   stage's real file (the WATO warm-up publishes a string from the costmap
   node). It teaches the edit, build, run, see loop before any algorithm.
10. **Hinty, not filled.** Plumbing that is not the lesson may be shown as
    complete code: how to make a timer, how to declare a dependency. The
    lesson itself gets hints up to pseudocode and stops there.
11. **Freedom stated.** Each stage lists the design choices that are the
    learner's (the data structure, the grid size, the heuristic), with one
    line on each trade-off. The brief says other approaches are welcome.

## 2. Pin the inputs

Take these from the conversation. Propose any that are missing and proceed.
Ask at most one question, and only when two readings lead to different repos.

| Input | Default when missing |
|---|---|
| Skill or topic | What the user named, written as "after this, the learner can …" |
| Learner | `background.md`, else an engineer new to the topic |
| Stack | The stack the user works in (ROS 2 + C++, Python + pixi, …). Python environments use pixi |
| Final demo | One observable behaviour a video can show (the robot drives to a clicked goal) |
| Stages | 3 to 6, plus stage 0. Each one teaches one skill, at 1 to 4 hours |
| Out of scope | What gets spoofed (rule 3) |
| Folder | `~/exercises/<slug>/` (the slug names the skill: `ros2-navigation`, `ekf-imu`). If it exists, add a word, never overwrite |
| Solution folder | `~/exercises/.solutions/<slug>/`, outside the learner's repo |
| Hint depth | Very hinty: concept, steps, pseudocode outline, pitfalls; never the body |

## 3. Repo layout

```
<folder>/
  README.md          the brief: goal, demo, what is given, what you build, rules, stage table, setup, how to check
  REQUIREMENTS.md    the spine: data-flow diagram, contract table, then per stage R-numbered requirements and parameters
  stages/
    00-warmup.md
    01-<slug>.md ... one guide per stage, shape in references/stage-template.md
  check.sh           fast build plus checks; ./check.sh builds all, ./check.sh 2 runs stage 2's checks
  checks/            black-box probes per stage: feed a synthetic input, assert the output, name the R-number that failed
  src/ or packages/  the skeleton: given parts complete, stage parts as compiling stubs
  config/            parameter files (rule 5) and the viewer layout
```

Each stub carries one comment: the contract it must meet and the stage guide
that covers it (`// Stage 1: see stages/01-costmap.md`). No other TODO text,
because the guide holds the help.

## 4. Workflow

Each step ends at its "done when".

1. **Design the ladder and the contracts.** List the stages in data-flow
   order. Write the data-flow diagram and the contract table of
   `REQUIREMENTS.md` first: each seam with its producer, consumer, type, unit,
   frame and rate. Done when every stage's inputs come from the given parts or
   an earlier stage, and the last stage produces the demo.
2. **Build the reference solution first**, in the solution folder. Make the
   demo work end to end. Keep a bug log: every error you hit, its signature (the
   compiler line, the log line, the wrong number) and its fix. These become the
   pitfalls and the "if you see" lines in the guides. Done when the demo runs
   and the log has an entry for each stage.
3. **Carve the skeleton out of the solution.** Copy it to the folder. Keep the
   given parts whole. Empty each stage's core down to its constructor, and its
   node down to what stage 0 needs. Done when the skeleton builds, launches,
   and shows the raw input in the viewer.
4. **Write the checks.** One probe per stage, black-box only: it feeds a
   synthetic input with a known answer and compares the output (the WATO
   costmap probe: one 2 m return straight ahead must give cell (170, 150) at
   100, with the slope reaching 0 at 1 m). On failure, a probe prints the
   R-number and the guide section to read. Run every probe against the
   solution (it must pass) and against the skeleton (it must fail with that
   pointer). Done when both runs behave so.
5. **Write the docs**: `README.md`, `REQUIREMENTS.md`, then one guide per
   stage from `references/stage-template.md`. Write in simple English, and
   define each term at its first use. Done when every stage has its guide.
6. **Sweep for consistency.** Grep each topic, frame, parameter, path and
   command in the docs against the skeleton and the config files. Done when
   every name resolves and every number matches its one source.
7. **Cold check.** Copy the repo to a new folder. Follow the README setup
   exactly, then run `./check.sh`. Done when it builds, stage 0's check gives
   the result the README promises, and every later stage fails with its
   pointer.
8. **Hand off** (section 6).

## 5. Working the exercise with the learner

After the hand-off, the learner works in the repo, usually with mn-companion on.

- A hint request climbs one rung of the stage guide's ladder, never two. The
  ladder is question, concept, pseudocode outline, then the pitfall. Code for
  the lesson comes only when the learner asks for it outright.
- On "check": run `./check.sh <stage>`. Report the failing R-numbers and the
  first compiler error. Quote the failing line's text with its `file:line`,
  because line numbers move while the learner edits.
- Code given in chat is final and paste-ready. Never show a wrong variant
  first, and never put notes to the learner in code comments: learners paste
  code verbatim, comments included.
- Open the solution folder only to grade or to settle a dispute about a
  requirement. Never paste from it.
- When the learner hits a trap the guide lacks, add it to that stage's
  pitfalls, and say so in one line.

## 6. Final reply

Five to eight lines. Give the folder and how to start (`README.md`, then
`stages/00-warmup.md`). Give the stage table with hours, the check command and
its current output, the solution folder (and that it stays closed while the
learner works), and what you did not run. Suggest turning on mn-companion for
the session.
