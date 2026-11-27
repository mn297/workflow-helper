# Templates: stage guide, brief, requirements

The examples come from the costmap stage of the WATonomous ASD assignment.
They show the depth of each section, not its content.

## Stage guide: `stages/NN-<slug>.md`

Keep the sections in this order, so the learner always finds a hint in the
same place. Drop a section only when it has nothing to say.

````markdown
# Stage 1: Costmap (about 3 h). Teaches: turning a sensor scan into a grid

**Done looks like:** in Foxglove, `/costmap` shows the walls around the robot,
with a grey slope about 1 m wide, refreshing at about 10 Hz. When you drive,
the whole map turns with the robot.

## Contract

| | Topic | Type | Frame | Rate |
|---|---|---|---|---|
| In | `/lidar` | `sensor_msgs/msg/LaserScan` | `robot/chassis/lidar` | 10 Hz |
| Out | `/costmap` | `nav_msgs/msg/OccupancyGrid` | same as the scan | one per scan |

Required constructs: 1 subscriber, 1 publisher. No timer: each scan drives one publish.

## Requirements

- **R1.1** The node publishes one `/costmap` for each `/lidar` message it receives.
- **R1.2** A return at range r and angle θ marks the cell under (r·cos θ, r·sin θ) with 100.
- **R1.3** The node ignores returns outside (`range_min`, `range_max`), as well as `inf` and `NaN`.
- **R1.4** Each cell within `inflation_radius` of an obstacle holds at least `max_cost·(1 − d/inflation_radius)`.
- **R1.5** The header copies the scan's header, and `info` describes the grid exactly.

## Parameters

Each value is set in `config/costmap.yaml`. The table mirrors that file.

| Name | Value | Unit | Why this value |
|---|---|---|---|
| `resolution` | 0.1 | m/cell | finer than the robot, coarse enough to stay fast |
| `width`, `height` | 300 | cells | ±15 m around the lidar |
| `inflation_radius` | 1.0 | m | the robot's half-width plus a margin |

## Background

Two to five short paragraphs on the ideas the stage needs, each term defined
at its first use: an occupancy grid, a row-major index, a frame. Link one
outside page for each idea.

## Approach

The steps in words, in the order the data flows. No code bodies.

1. On each scan, reset the grid to 0.
2. For each valid return, convert polar to Cartesian, then Cartesian to a cell.
3. …

## Your design choices

- How the grid is stored: a flat `std::vector<int8_t>` (matches `OccupancyGrid::data`)
  or a 2D container (easier to index, but needs flattening on every publish).
- Where the logic lives: the core class (testable without ROS) or the node.

## Plumbing you may copy

Complete code for what is not the lesson: creating the subscriber, adding
`nav_msgs` to `package.xml` and to `ament_target_dependencies` in CMake.

## Hints

<details><summary>Hint 1: a question</summary>
Where is cell (0, 0) in metres, and where is the lidar?
</details>

<details><summary>Hint 2: the concept</summary>
`info.origin` is the grid's corner, in the scan's frame. Put the lidar at the
centre: origin = (−width·res/2, −height·res/2).
</details>

<details><summary>Hint 3: a pseudocode outline</summary>

```
for each beam i:
    if range is not valid: skip
    cell = to_cell(range, angle_min + i·angle_increment)
    if cell is inside the grid: grid[cell] = 100
```
</details>

## Pitfalls

Each pitfall comes from the bug log of the reference build. Give its signature,
then its fix.

- `static_cast<int>(-0.5)` gives 0, so a point just off the grid's edge lands
  in cell 0. Use `std::floor` before the cast.
- `range <= min || range >= max` lets `NaN` through, because every comparison
  with NaN is false. Write the test in its positive form and negate it.
- "fatal error: nav_msgs/msg/occupancy_grid.hpp: No such file": the package is
  in `find_package` but missing from `ament_target_dependencies`.

## Checkpoint

```bash
./check.sh 1
```

Healthy: `stage 1: R1.1 to R1.5 pass`. On a failure, the probe names the
R-number and the section of this guide to reread.

## Stretch

One optional extension that deepens the skill: ray-trace the free cells
between the lidar and each hit, and mark them 0 while the rest stay unknown
(−1).
````

## Brief: `README.md`

1. **Goal**, in one sentence, and the demo the learner will record.
2. **What you get**: the given parts, each with one line on what it does,
   including every spoof and the reason for it.
3. **What you build**: the stage table, with each stage's number, name, skill
   taught, hours and checkpoint.
4. **Rules**: whether AI tools and groups are allowed, how to submit, that
   other approaches are welcome, and the solution policy.
5. **Setup**: exact commands, each with the output that shows it worked.
6. **The loop**: edit, then `./check.sh N`, then view. Say when to use the
   slow, real build.
7. **Viewer how-tos**: open the layout, and produce every input the learner
   must produce (click a goal, publish a request).

## Requirements: `REQUIREMENTS.md`

1. The data-flow diagram: given parts and stages, each arrow labelled with its seam.
2. The contract table: one row per seam, with producer, consumer, type, unit, frame and rate.
3. Per stage: its R-numbered requirements and its parameter table, copied
   from the stage guide, which is the single source.
4. The done checklist: one line per stage, plus the demo and the submission.
