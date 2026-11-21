# Example: live RKO-LIO in the Rerun viewer of a Unitree B2

The question, in the user's words: "rko-lio publish back what? and how we render it? I need
see full bird eye view loop. We send those input and what output we get at what rate, and how
we use those output in what loop and how render in what loop." Then: "each component receive
what and from who and output what to who exactly is unclear. Need dim, type, shape of data and
rate, and what it contains and its meaning."

The system: `tools/b2_rerun.py live` (`viz-live`) subscribes to the B2's ROS 2 topics and
streams them to a Rerun viewer. The plan adds RKO-LIO (lidar-inertial odometry, the `rko-lio`
PyPI package) inside that process. The robot or an Isaac sim publishes the topics.

## Scope sentence

From `/dog_imu_raw` and `/rslidar_points` to the Rerun viewer's `World (rko_lio)` tab, through
the `viz-live` process, on the robot and on the sim. Planned: `viz-live` runs today, RKO-LIO
inside it does not.

## Direct answers

- **Publishes back:** nothing. RKO-LIO runs as a library inside `viz-live` (L1). It returns
  arrays to our worker (E7 to E9), and the worker logs them to Rerun (E10 to E12). No topic,
  no TF, nothing to the robot.
- **Per time step or per frame:** IMU per sample (E5, buffered), registration per lidar sweep
  (E6).
- **Output rate:** one pose per sweep (E8): 10 Hz on the robot, about 6.7 Hz in the sim.
- **Used in what loop:** rendering only. No controller reads the pose.
- **Rendered in what loop:** the viewer's renderer (V2) draws once per screen frame from the
  newest values at the time cursor (E15).

## Component diagram

Legend: `E` edge (one arrow, one data flow), `S` source on the robot or sim, `C` component in
`viz-live`, `L` library called inside a component's thread, `V` component in the Rerun viewer
process. Each arrow has one sender, one receiver and one ID. The ID keys into the data
dictionary below.

```
ROBOT or SIM         │ viz-live process                                         │ Rerun viewer process
(publish on DDS)     │ (subscribes only, publishes nothing)                     │
                     │                                                          │
S1 IMU driver ─E1─┐  │                                                          │
S2 lidar ─────E2──┼──┼─► C1 ROS callbacks ─E3─► C2 LiveBuffer+flush ───E13──────┼─► V1 data store ─E15─► V2 renderer
S3 other pubs E14─┘  │   ROS thread,             ROS thread, 10 Hz timer        │      ▲                  ~60 fps
                     │   once per message                                       │      │
                     │        │                                                 │      │
                     │        E4                                                │      │
                     │        ▼                                                 │      │
                     │   C3 RKO worker ─────────E10 pose, E11 path, E12 map─────┼──────┘
                     │   worker thread, once per queue item                     │
                     │     │ E5 add_imu          ▲ E7 corrected scan            │
                     │     │ E6 register_scan    │ E8 pose                      │
                     │     ▼                     │ E9 local map                 │
                     │   L1 RKO-LIO library, runs inside C3's thread            │
```

## Data dictionary (one row per arrow)

Rates are robot / sim. Grades: `measured`, `read` (code or docs), `planned`, `unchecked`.

| E | From → to | Carrier | Type, shape, dtype, size | Contents: fields, units, frame, clock | Rate | Meaning | Grade |
|---|---|---|---|---|---|---|---|
| E1 | S1 IMU driver → C1 | DDS `/dog_imu_raw` | `sensor_msgs/Imu`, ~330 B | header stamp (robot clock); `linear_acceleration` 3×float64 m/s², gravity included; `angular_velocity` 3×float64 rad/s; `orientation` xyzw float64; frame `dog_imu_link` | 500 / ~33 Hz | how the body accelerates and turns between two sweeps | read (bag notes) |
| E2 | S2 lidar driver → C1 | DDS `/rslidar_points` | `sensor_msgs/PointCloud2`, organized 1800×32 = 57 600 points × 26 B = 1.5 MB | per point: `x y z` float32 m in `rslidar`, `intensity` float32, `ring` uint16 (beam 0 to 31), `timestamp` float64 absolute s; header stamp = sweep end, first point 0.0996 s earlier; about half the points NaN (no return) | 10 / ~6.7 Hz | one 360° sweep, taken over 0.1 s while the body moves | read (bag notes); sim N unchecked |
| E14 | S3 other publishers → C1 | `/lowstate`, `/odommodestate`, ... | unchanged | joints, leg odometry, sport mode | 500 Hz and lower | robot model and plots; RKO-LIO does not use them | read |
| E3 | C1 → C2 | call `LiveBuffer.add` | tuple `(topic str, recv_ns int, CDR bytes)` | the message bytes as received; `recv_ns` = this machine's clock at arrival | every message; 500 Hz topics thinned to `--decimate-hz` | messages waiting for the next flush | read (`b2_rerun.py`) |
| E4 | C1 → C3 | `queue.Queue` (new) | same tuple | only `/dog_imu_raw` and `/rslidar_points`, never thinned | ~510 / ~40 per s | RKO-LIO's input, in arrival order | planned |
| E5 | C3 → L1 | call `add_imu(time, acceleration, angular_velocity)` | int ns; float64 (3,); float64 (3,) | from E1; header stamp as ns; IMU frame (L1 applies the IMU-to-base extrinsic) | once per IMU message | one IMU sample, buffered until the next sweep | read (`lio_pipeline.py`) |
| E6 | C3 → L1 | call `register_scan(start_time_ns, end_time_ns, scan, timestamps)` | int; int; float64 (N,3), N ≈ 28 800 after NaN rows drop; int64 (N,) | xyz m in `rslidar`; per-point time ns; start = first point, end = header stamp | once per sweep | one sweep to correct for motion and match to the map | read |
| E7 | L1 → C3 | return of `register_scan` | float64 (N,3) | the sweep with the motion removed, lidar frame | once per sweep | unused: the raw sweep already renders (E13) | read |
| E8 | L1 → C3 | `lio.pose()` | float64 (4,4) | transform of `base_link` in the RKO-LIO world frame at sweep end; translation m; world origin at the start pose | once per sweep | where the body is | read |
| E9 | L1 → C3 | `lio.map_point_cloud()` | float64 (M,3), M unchecked | voxel map points, world frame, 0.4 m voxels, points beyond 60 m dropped | when C3 asks, every ~2 s | what RKO-LIO has seen so far | read |
| E10 | C3 → V1 | `rr.log("/tf/base_link", Transform3D)`, gRPC | translation (3,), rotation | child `base_link`, parent `rko_lio`; on timeline `receive_time` = E2's `recv_ns` and `header_time` = sweep end | once per sweep | moves the robot model and the sweep in the world tab | planned |
| E11 | C3 → V1 | `rr.log("/rko_lio/trajectory", LineStrips3D)`, gRPC | one new vertex (3,) | path in `rko_lio` | once per sweep | the path so far | planned |
| E12 | C3 → V1 | `rr.log("/rko_lio/map", Points3D)`, gRPC | float32 (M,3), colors uint8 (M,3) by height | `rko_lio` frame | every ~2 s | the map | planned |
| E13 | C2 → V1 | `rr.send_columns` per topic, gRPC | one batch per topic per 0.1 s | `/rslidar_points` as Points3D in `rslidar`; static `/tf/rslidar` in `base_link` (URDF extrinsic); joint angles; plots | every 0.1 s | everything `viz-live` shows today | read |
| E15 | V1 → V2 | latest-at query | — | for the time cursor, the newest value of each entity at or before it; frame chain `rslidar` to `base_link` (static) to `rko_lio` (E10) | once per screen frame | what you see | read (Rerun) |

## Component cards

| Component | Runs in | Triggered by | Reads | Writes | Keeps | Cost |
|---|---|---|---|---|---|---|
| S1 IMU driver | robot (or `sim_publisher.py`) | sensor clock | — | E1 | — | — |
| S2 lidar driver | robot `rslidar_sdk` (or `sim_publisher.py`) | end of each sweep | — | E2 | — | — |
| C1 ROS callbacks | `viz-live`, ROS thread (`rclpy.spin`) | each arriving message | E1, E2, E14 | E3 (all), E4 (IMU and sweeps) | nothing | µs (copies bytes) |
| C2 LiveBuffer + flush | `viz-live`, ROS thread | timer, 10 Hz | E3 | E13 | pending messages per topic, last kept time per topic | ms per batch, unchecked |
| C3 RKO worker (new) | `viz-live`, own thread | each E4 item | E4, E7, E8, E9 | E5, E6, E10, E11, E12 | one sweep waiting for IMU past its end; time of the last map log | decode ~ms, unchecked |
| L1 RKO-LIO | inside C3's thread | each call | E5, E6 | E7, E8, E9 | IMU buffer, voxel map, pose history | ~10 ms per `register_scan` (measured, 11 ms mean) |
| V1 data store | Rerun viewer process | each gRPC chunk | E10 to E13 | E15 | every logged value on its timelines | memory grows with the session |
| V2 renderer | Rerun viewer process | each screen frame, ~60 fps | E15 | the screen | camera, time cursor | GPU |

## Cause-effect chain: sweep to screen

| Hop | Edges | Latency | Grade |
|---|---|---|---|
| sweep end to message on DDS | E2 | driver latency | unchecked |
| DDS to C1 | E2 | < 1 ms on one machine | unchecked |
| C1 to C3, wait for IMU past sweep end | E4 | ≤ 2 ms at 500 Hz IMU | planned |
| registration | E6, E8 | ~10 ms | measured |
| pose to viewer | E10 | ms | unchecked |
| raw sweep to viewer | E3, E13 | ≤ 100 ms (flush timer) | read |

Traps and fixes:
- **Pose stamped with compute time.** V2 picks the newest pose at or before the sweep's time,
  so a pose stamped 10 ms late leaves the sweep on the previous pose, 100 ms of walking behind.
  Fix: E10 carries the sweep's `recv_ns` and header stamp.
- **Thinned IMU.** C2 thins 500 Hz topics for plotting. RKO-LIO needs every sample. Fix: E4
  leaves C1 before any thinning.
- **Ordering precondition.** E6 needs every E5 sample up to the sweep's end time. Fix: C3 holds
  the sweep until an IMU stamp passes its end, with a timeout.
- **Two clocks.** Robot: header stamps on E1 and E2. Sim: "wall clock at the first step plus
  sim time" on both, per-point time in `timestamp`. Never feed `recv_ns` into E5 or E6.

## Loops

```
control:  browser ─► sim_viser ─► /api/sport/request ─► robot or sim moves
                                                              │ sensors (E1, E2)
view:     V2 renderer ◄─ V1 ◄─ viz-live: C1, C2, C3, L1 ◄─────┘
```

The loop closes through the human watching. E8 feeds no controller yet; a later go-to
controller would read it.

## Recommendation, then unchecked

Run RKO-LIO in-process (above). The rejected option, the `rko_lio` ROS node, would publish
odometry and TF on the wire: it needs an isolated DDS domain on `lo`, a relay node, and a
RoboStack build that the Python 3.12 environment lacks.

Unchecked: RKO-LIO with the sim's ~33 Hz IMU; the sim's points per sweep; the map size M; the
driver latency of `/rslidar_points`.
