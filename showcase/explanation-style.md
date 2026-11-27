# Explanation style: two examples

Each example is one question with two responses. A one-line label says which response is the bad one and
which is the good one. The key after each pair says where to look.

- [Example 1: a bug fix in code](#example-1-a-bug-fix-in-code)
- [Example 2: a paper](#example-2-a-paper)

## Example 1: a bug fix in code

### The question

**roseye shows the live messages of a ROS 2 topic. On a robot simulation it matched the topics and showed no
message. How did the fix work?**

Two terms first. A *tap* is the DDS reader that roseye opens on a topic to get each message's raw bytes.
*Cyclone DDS* is the DDS library under roseye. (roseye is now named roslurk. Both names mean the same code.)

---

### Response 1

**Bad.** Correct, but all prose: no picture, no path to the line that acts, and one word for two objects.

> I changed one line's worth of code: the reader type now declares no fields.
>
> **The problem:** roseye's tap tells Cyclone DDS "this topic's messages are one list of bytes" (`data: sequence[uint8]`). Cyclone checks every incoming message against that layout before roseye sees it. A list starts with its length, so Cyclone read a message's first 4 bytes as that length. For any message that starts with a header, those bytes are the timestamp's seconds, about 1.8 billion. That is far longer than the message, so Cyclone dropped it and printed `deserialization failed`. `String` topics worked only by luck, because a string really does start with its length.
>
> **The fix:** in `src/roseye/dds_observer.py`, `_raw_type` now builds the reader type with no fields. With no fields there is nothing for Cyclone to check, so every message passes. roseye still gets the raw bytes untouched and forwards them to the page, which decodes them.
>
> **Proof:** on test domain 72, `Imu` and `PoseStamped` publishers at 20 Hz each gave 0 messages before the fix and about 160 each after, with no error lines. The new tests F316 and S307 lock it in.
>
> It is not yet checked on your live sim. Restart `serve` and click `/joint_trajectory_controller/controller_state` to confirm.

---

### Response 2

**Good.** The answer comes first, then the contract, the trace and the recipe, with real bytes and a call chain.

> **The fix removes the one field from the tap's reader type. Cyclone then has nothing to check, so it stops dropping messages.** The drop was never in roseye's code. It happened in Cyclone's C code, in `dds_stream_normalize` (called at `pysertype.c:195`), before any Python ran.
>
> **1. What is the tap's reader type?**
>
> DDS opens no reader without a type: a name and a list of fields. The *reader type* is the one roseye's tap declares. The *publisher's type* is the one the robot's node writes with. *CDR* is the byte encoding DDS uses. CDR bytes hold no field names, so a reader makes sense of them only through a field list.
>
> | Stage | Runs in | Takes in | Gives back |
> |---|---|---|---|
> | Publisher | the robot's node | a message object, such as `sensor_msgs/msg/Imu` | CDR bytes, laid out by the publisher's type |
> | Cyclone's match | discovery | the type name of the writer and of the tap | a match when the two names are equal |
> | Cyclone's check | Cyclone's receive thread, C | the bytes and the tap's reader type | the same bytes, or nothing and one log line |
> | The tap's `take()` | roseye's taps thread, Python | the bytes that passed | the bytes, not decoded, sent to the page |
> | The page | browser | the bytes and the `.msg` text | the decoded fields |
>
> What always holds:
> - Cyclone matches by the type's name. It checks each message by the reader type's fields.
> - Cyclone does not check bytes that come after the last declared field.
>
> The wrong picture is "roseye's code rejects the message". roseye's code runs on `take()`, after the check. A dropped message never reaches it.
>
> **2. How does one message get dropped?**
>
> The case is one message that starts with a `std_msgs/Header`, stamped at second 1795446452. These are its first bytes, read twice:
>
> ```
> off  bytes                          by the publisher's type            by the tap's old reader type
>   0  00 01 00 00                    encoding: CDR, little-endian       same
>   4  b4 56 04 6b                    stamp.sec     = 1795446452         count = 1795446452
>   8  a8 bb 14 0f                    stamp.nanosec = 253017000          items 0 to 3
>  12  0a 00 00 00                    frame_id length = 10               items 4 to 7
>  16  62 61 73 65 5f 6c 69 6e 6b 00  frame_id = "base_link\0"           items 8 to 17
> ```
>
> The old reader type had one field, `data: sequence[uint8]`. CDR writes every sequence as a 4-byte count, then that many items. So bytes 4 to 7 read as a count of 1.8 billion items. The message is far shorter. Cyclone drops it.
>
> The three types side by side. The name is the same in all three. Only the field list differs.
>
> ```
>  The publisher's type                    The tap's reader type, old           The tap's reader type, fixed
>  (generated from Imu.msg)
>  ──────────────────────────────────────  ───────────────────────────────────  ───────────────────────────────────
>  struct sensor_msgs::msg::dds_::Imu_ {   class Raw(IdlStruct,                 class Raw(IdlStruct,
>    Header_ header;                           typename="sensor_msgs::msg::         typename="sensor_msgs::msg::
>      // int32  sec                                     dds_::Imu_"):                        dds_::Imu_"):
>      // uint32 nanosec                     data: sequence[uint8]                # no field
>      // string frame_id                    # 4-byte count, then the items       # Cyclone reads 0 bytes
>    Quaternion_ orientation;
>    double orientation_covariance[9];
>    ...
>  };
> ```
>
> The call chain, from the packet to the line that acts. It is exact: read in the source of the `cyclonedds` Python package 11.1.0 and its C core.
>
> ```
> UDP packet arrives                                    Cyclone's receive thread, C
>  → deliver_user_data                                  ddsi_receive.c:2192
>  → remote_make_sample                                 ddsi_receive.c:2015
>  → get_serdata                                        ddsi_receive.c:1996
>  → ddsi_serdata_from_ser_err                          ddsi_receive.c:1999    calls the reader type's from_ser
>  → serdata_from_ser                                   pysertype.c:286        copies the bytes
>  → serdata_from_common                                pysertype.c:274
>  → ddspy_serdata_populate_key                         pysertype.c:277
>  → dds_stream_normalize(bytes, the tap's reader type) pysertype.c:195        ◄── DECIDES: fit or drop
>       no fit → no sample → log                        ddsi_receive.c:2104
>       "deserialization <topic>/<type> failed (for reasons unknown)"
>  ─────────────────────────────────────────────────────────────────────────────────────────────────────
>  → DataReader.take()                                  roseye's taps thread, Python: only messages that fit
>  → _keep_bytes                                        returns the bytes as they came, no decode
> ```
>
> The fix is the reader type's body, in `_raw_type` (`dds_observer.py`):
>
> ```python
> class Raw(IdlStruct, typename=dds_type_name):    # the name: Cyclone matches the tap to the writer by it
>     deserialize = classmethod(_keep_bytes)       # take() gives back the raw bytes
>                                                  # no field: Cyclone reads 0 bytes, so every message fits
> ```
>
> The field list decides. `_keep_bytes` does not: it runs after the check. What breaks without each piece:
> - **With the `sequence[uint8]` field back:** every stamped message is dropped.
> - **Without the exact type name:** the tap matches no writer, and no byte arrives.
> - **Without `_keep_bytes`:** Python builds an empty object and the bytes are lost. (Deduced, not run.)
>
> Change the first field of the message, and the old reader type gives a different result:
>
> | Message | Bytes 4 to 7 | The old reader type reads | Result, measured over 8 s |
> |---|---|---|---|
> | `Imu` at 20 Hz, stamp set | `stamp.sec`, about 1.8 billion | a count far past the end | dropped: 0 received |
> | `std_msgs/String` "Hello" | `06 00 00 00`, the string's length | a count of 6, and 6 bytes follow | passes by chance |
> | `JointState`, stamp 0 | `00 00 00 00` | an empty sequence; the rest is not checked | passes: 146 received |
>
> That table is why the old tests passed. They used a `String`, and a `JointState` with the stamp at 0.
>
> **3. How do I check it, and when does it break?**
>
> Run it, with the log in a file:
>
> ```sh
> pixi run roseye serve --on 0 --port 8767 > /tmp/roseye-live.txt 2>&1
> ```
>
> Click a topic whose message starts with a header. Then read two things:
>
> | Cue | Healthy | Broken |
> |---|---|---|
> | `received` in the panel | rises | stays 0 while `matched` is 1 |
> | `grep -c deserialization /tmp/roseye-live.txt` | 0 | one line per dropped message |
>
> Before the fix, the bench gave `matched` 1, `received` 0 and 279 `deserialization ... failed` lines in 8 s. After it, each topic gave about 160 messages and no error line. Tests F316 and S307 hold it.
>
> Two limits:
> - **`matched` 0 is a different failure.** A writer that announces its own XTypes type (the full type description DDS can send during discovery) refuses a reader type with no field. No ROS writer announces one. A plain DDS writer can.
> - **Big-endian messages.** The check also sets the message's byte-order flag to the host's (`pysertype.c:198-199`). With no field, no byte is swapped, but the flag still changes. This is a known risk, not yet tested.
>
> To find the next one alone: search the Cyclone source for the log text, `failed (for reasons unknown)`. It leads to `ddsi_receive.c:2104`, and the chain above runs up from there.

---

### Key

**Response 1** is a real answer, given before the style rules existed. It is correct. The reader then needed
11 more turns to understand the fix.

**Response 2** follows the rules. It was written for this page from the same fix. Each number and each
`file:line` in it comes from the repo, its spec note or the Cyclone source. It holds what those 11 turns
asked for.

| Look at | Response 1 | Response 2 |
|---|---|---|
| The first sentence | What changed | What changed, why it works, and that the drop was not in roseye's code |
| The line that acts | "Cyclone checks" | `dds_stream_normalize`, `pysertype.c:195`, marked in a call chain |
| Words | "layout" for two objects | "the publisher's type" and "the tap's reader type" |
| Terms | CDR is not named | CDR and XTypes are defined at first use |
| The hidden rule | "A list starts with its length" | `sequence[uint8]`: "4-byte count, then the items", beside the declaration |
| The picture | none | the bytes read twice, three types side by side, the call chain |
| In and out | prose | one row per stage: where it runs, what it takes in, what it gives back |
| Which piece decides | not said | the field list decides; what breaks without each piece |
| A changed input | "worked only by luck" | three messages, three results, measured |
| How to check | "restart and click" | the command, the two cues, healthy against broken |
| How sure | not said | "exact: read in the source"; "deduced, not run"; "not yet tested" |

## Example 2: a paper

### The question

**How does a Task Space Region work? (Berenson, Srinivasa and Kuffner, "Task Space Regions: A Framework for
Pose-Constrained Manipulation Planning", IJRR 2011.)**

### Response 1

**Bad.** True, but it follows the paper's order and repeats its claims: no shape, no unit, no worked case.

> Task Space Regions (TSRs) are a framework for pose-constrained manipulation planning. The paper presents a unified approach with three main components: a constraint representation, constraint-satisfaction strategies, and a general planning algorithm called CBiRRT2.
>
> **Key idea.** A TSR describes end-effector constraints as a subset of SE(3). It is defined by a transform T0_w, an end-effector offset Tw_e and a bounds matrix Bw. The representation is intuitive to specify, can be sampled efficiently, and makes the distance computation fast, which makes it ideal for sampling-based planners.
>
> **How it is used.** TSRs can act as goal sets or as constraints over the whole path. The planner combines rejection, projection and direct sampling to generate configurations on the constraint manifold. For articulated objects, TSRs can be chained together into TSR Chains, and TSRs can be intersected to represent pose uncertainty.
>
> **Results.** The authors prove probabilistic completeness and demonstrate the framework on six example problems, on a 7-DOF WAM arm and the HRP3 humanoid. The examples include clearing a table, solving a maze puzzle and moving a heavy object. The results illustrate the efficiency and versatility of the approach.
>
> **Takeaway.** TSRs balance expressiveness against simplicity, which makes them a practical and flexible tool for manipulation planning.

### Response 2

**Good.** It follows the data, not the paper: one pose goes through every equation, with units and section numbers.

> **A Task Space Region (TSR) is a box of allowed hand poses: a frame, plus a lowest and a highest value for each of the 6 pose axes, measured from that frame. A planner asks it two things: how far is this pose from the box, and give me a pose inside the box.** A TSR is not a planner and not a path. The planner in the paper is CBiRRT2. The TSR only says which poses are allowed.
>
> Three terms. The *end effector* is the hand or the tool tip. A *pose* is a position and an orientation: 6 numbers. A *configuration* `q` is the list of joint angles.
>
> **1. What is a TSR?** (section 4.1)
>
> | Part | Type | Unit | Meaning |
> |---|---|---|---|
> | `T0_w` | 4×4 transform | m and rad | The pose of a frame `w` in the world. `w` usually sits on the object. |
> | `Tw_e` | 4×4 transform | m and rad | A fixed offset from `w` to the end effector `e`, such as a point between the fingers. |
> | `Bw` | 6×2 matrix | rows 1 to 3 in m, rows 4 to 6 in rad | The lowest and highest allowed x, y, z, roll, pitch and yaw, in the axes of `w`. |
>
> Each row of `Bw` does one of three jobs: `(0, 0)` fixes the axis, `(lo, hi)` allows a band, and `(-inf, inf)` or `(-pi, pi)` frees it.
>
> | Operation | Takes in | Gives back | The planner uses it to |
> |---|---|---|---|
> | Distance (section 4.2) | joint angles `q` and the TSR | `Δx`, 6 numbers, and its length `‖Δx‖` | pull a configuration onto the constraint |
> | Sample (section 4.3) | the TSR | a pose of the end effector in the world | pick a goal pose, then solve the joint angles for it |
>
> What always holds: the region is a box, one band per axis. Rotation is in roll, pitch, yaw. A metre and a radian count the same in `‖Δx‖`, unless you weigh them.
>
> **2. How is the distance computed?**
>
> The case is the paper's maze puzzle (section 7.2). A robot draws through a maze with a pen. The tip must stay on the table. The pen may tilt up to `α` in roll and in pitch. The paper's TSR (equation 17) puts `w` at the centre of the maze, with z up and no rotation, and sets `Tw_e` to the identity. With `α = 0.4`:
>
> ```
>           low     high
> x        -inf    +inf     m      anywhere on the table
> y        -inf    +inf     m
> z         0       0       m      the tip stays on the table
> roll     -0.4    +0.4     rad    tilt up to α
> pitch    -0.4    +0.4     rad
> yaw      -pi     +pi      rad    any turn about the pen
> ```
>
> The pose below is illustrative, not from the paper: the tip is 12 mm above the table, and the pen is rolled 0.5 rad.
>
> 1. **Joint angles to hand pose.** Forward kinematics gives `T0_s`, the end effector in the world.
> 2. **Remove the offset** (equation 5): `T0_s' = T0_s · (Tw_e)⁻¹`. Here `Tw_e` is the identity, so nothing changes.
> 3. **Express it in `w`** (equation 6): `Tw_s' = (T0_w)⁻¹ · T0_s'`. Here this only subtracts the maze centre.
> 4. **Read it as 6 numbers** (equation 7): the translation, then roll `= atan2(R32, R33)`, pitch `= -asin(R31)`, yaw `= atan2(R21, R11)`, where `R` is the rotation part of `Tw_s'`. Result: `d = [0.300, -0.200, 0.012, 0.5, 0.1, 2.0]`.
> 5. **Clamp each row** (equation 8): below the band, `Δx = d - low`. Above it, `Δx = d - high`. Inside, 0.
>
> ```
> row       d        band            Δx
> x        0.300    (-inf, inf)     0
> y       -0.200    (-inf, inf)     0
> z        0.012    (0, 0)          0.012    above the band: d - high
> roll     0.500    (-0.4, 0.4)     0.100    above the band: d - high
> pitch    0.100    (-0.4, 0.4)     0
> yaw      2.000    (-pi, pi)       0
>
> ‖Δx‖ = sqrt(0.012² + 0.100²) = 0.1007
> ```
>
> 6. **Compare.** The paper's tolerance is `ε = 0.001` (section 7). 0.1007 is larger, so this configuration breaks the constraint.
> 7. **Project** (Algorithm 1): `Δq = Jᵀ(JJᵀ)⁻¹ Δx`, then `q ← q - Δq`. `J` is the Jacobian: the matrix that maps joint speeds to hand speed. Repeat from step 1 until `‖Δx‖ < ε`. Only `q` carries over between rounds.
>
> ```
> q ──FK──► T0_s ──·(Tw_e)⁻¹──► T0_s' ──(T0_w)⁻¹·──► Tw_s' ──roll,pitch,yaw──► d ──clamp by Bw──► Δx ──► ‖Δx‖
> ▲                                                                                                │
> └───────────────────── q ← q - Jᵀ(JJᵀ)⁻¹ Δx     while ‖Δx‖ ≥ ε ──────────────────────────────────┘
> ```
>
> Two things the equations do not show at first sight:
> - **`Δx` points to the nearest edge, not to the centre.** The roll goes back to 0.4, not to 0.
> - **Several roll, pitch, yaw triples mean the same rotation.** The paper also tries the equivalent triples `{Δx4 ± π, -Δx5 ± π, Δx6 ± π}` and keeps the smallest length (section 4.2).
>
> Change `α` and row 4 moves first:
>
> | `α` (rad) | Roll band | `Δx` of roll | `‖Δx‖` |
> |---|---|---|---|
> | 0.3 | (-0.3, 0.3) | 0.200 | 0.2004 |
> | 0.4 | (-0.4, 0.4) | 0.100 | 0.1007 |
> | 0.5 | (-0.5, 0.5) | 0 | 0.0120 |
>
> Sampling runs the same chain backwards (section 4.3, equation 9). Draw each of the 6 numbers uniformly inside its band. Build `Tw_sample` from them. Then `T0_sample' = T0_w · Tw_sample · Tw_e`. The maze uses no sampling: its pen starts and ends at given poses.
>
> **3. How do I use it, and how far can I trust it?**
>
> To write a TSR for a new task:
> 1. Put `w` on the object, where the task is easiest to say.
> 2. Set `Tw_e` to where the hand sits relative to `w`.
> 3. For each of the 6 rows, choose: fixed, a band, or free.
> 4. Say when it holds: at the end of the move only (a goal set, equation 11) or along the whole move (a pose constraint, equation 12).
>
> Check it on paper with two limiting cases. A pose inside every band must give `Δx = 0`. A TSR with every row at `(0, 0)` must be one single pose.
>
> What the evidence shows. The paper measured the maze for six values of `α`, 10 runs each, in simulation (Table 7.2):
>
> | `α` (rad) | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 |
> |---|---|---|---|---|---|---|
> | Average runtime (s) | >83.5 | >58.8 | >49.0 | 19.5 | 14.3 | 15.2 |
> | Success | 40% | 60% | 90% | 100% | 100% | 100% |
>
> - **What it supports:** a wider band makes the problem easier. Only `α` changes between columns, so the comparison is clean.
> - **What it does not show:** a run that reached 120 s counts as 120 s, so each ">" entry is a lower bound. With 10 runs, 14.3 s against 15.2 s is not a difference. It is one puzzle on one robot.
>
> Limits the paper states itself:
> - A uniform draw of the 6 numbers is not uniform over poses. The authors report no significant effect (section 4.3).
> - Coupled axes, such as a screw, do not fit a box (section 9).
> - There is no priority between constraints. Several TSRs mean "this one OR that one" (section 9).
> - Projection pushes samples toward the edge of the allowed set (section 9, Figure 18).
> - Algorithm 1 is the idea only. A real solver must also handle step size, singularities and joint limits (section 4.5).
>
> Where each fact comes from: the section or equation number beside it. The pose in step 4 and the `α` table under the diagram are computed here, not taken from the paper.

### Key

**Response 1** was written for this page in the usual summary style. No real answer to this question from
before the rules exists. Every sentence in it is true to the paper.

**Response 2** follows the rules and the skill `mn-paper-rewrite`. Each equation, bound and result was read in
the paper. The worked pose is illustrative and is marked so.

| Look at | Response 1 | Response 2 |
|---|---|---|
| Order | the paper's: components, idea, use, results | the data's: joint angles in, distance out |
| The first sentence | "a framework for pose-constrained manipulation planning" | what a TSR is, and the two things a planner asks it |
| Symbols | `T0_w`, `Tw_e`, `Bw`, SE(3) with no meaning given | each with its type, its unit and its meaning |
| The mechanism | "makes the distance computation fast" | 7 steps, each with its equation number and its number |
| A worked case | none | one pose, 6 rows, `‖Δx‖ = 0.1007` |
| A changed input | none | `α` from 0.3 to 0.5, and which row moves first |
| The evidence | "efficiency and versatility" | the paper's table, what it supports, what it does not show |
| Limits | none | five, each with its section |
| What is the paper's and what is not | not said | "illustrative, not from the paper"; "computed here" |

---

## The three views

Each good response has three numbered parts. Each part answers one question.

| Part | View | Question | Loose word |
|---|---|---|---|
| 1 | Contract | What is it? Each input and output, and what always holds. | declarative |
| 2 | Trace | How does it work? One real case, step by step, with the rule and the number at each step. | mechanistic |
| 3 | Recipe | How do I work with it? The command, the check, the failures. | imperative |

A short question gets one view, not all three. The good responses here are the full form, for a thing that is
new to the reader.

## Where the rules live

- `ubuntu/claude/CLAUDE.md`, section "Answering the owner": the rules for every reply.
- `skills/mn-explaining-new-topics`: the three views, and the rules for software internals.
- `skills/mn-paper-rewrite`: a paper in the order the data flows, with a contract per stage.
- `skills/mn-explain-doctor`: reviews a thread where an answer did not land, and writes the next rule.

## Limits

- These are two pairs, not a measurement.
- In Example 1, Response 1 answered a request for a quick summary, and Response 2 is the full form. The fair
  claim is not "longer is better". It is "Response 2 needs no follow-up question".
- In Example 2, Response 1 is not a real answer. It was written for this page.
- No good response here has been tested on a new reader yet.
