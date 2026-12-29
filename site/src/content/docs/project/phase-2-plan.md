---
title: 'Plan: Phase 2, navigation'
description: The six lessons of phase 2, the checks they need, and what SLAM, AMCL and Nav2 did with pai_bot on a CPU.
---

This page plans phase 2 of the [roadmap](/physic-ai-for-everyone/project/roadmap/) before any lesson is written. The order and the tolerances come from a check that we ran first: SLAM, localization and Nav2 with `pai_bot` in the world of [lesson 05](/physic-ai-for-everyone/lessons/05-simulated-sensors/), without a graphics card.

**Status:** in progress. [Lesson 06](/physic-ai-for-everyone/lessons/06-odometry/) is ready, the other five are planned. The maintainer approved the numbers marked **[A]** on 2026-12-28, and new ones for lesson 06, marked **[B]**, on 2026-12-29. If a lesson shows that one of them is wrong, it needs a new approval.

## The lessons in order

| Lesson | Topic | The robot can then |
| --- | --- | --- |
| 06 | Odometry and its error | say where it is, and how wrong that is |
| 07 | Sensor fusion | keep its heading with the gyroscope |
| 08 | SLAM | draw a map while it drives |
| 09 | Localization | find its place on a saved map |
| 10 | A goal with Nav2 | drive around an obstacle by itself |
| 11 | Behavior trees | decide what to do when the way is blocked |

Each lesson has an English and a Vietnamese page, `just lesson NN`, tests in `just test`, and written solutions. Everything runs without a display.

**Why this order.** [REP-105](https://www.ros.org/reps/rep-0105.html) splits the pose in two. `odom` → `base_link` is smooth but drifts. `map` → `odom` corrects the drift and may jump. Lessons 06 and 07 build the first part, 08 and 09 the second. [Nav2 needs both](https://docs.nav2.org/jazzy/getting_started/navigation_concepts/state_estimation/).

**What the check says about the order.** SLAM, AMCL and Nav2 also ran on the wheel odometry alone. So lesson 07 is not a technical condition for lesson 08. It comes first because it removes the turn error that phase 1 left open, and because it changes who publishes `odom` → `base_link`. It did not make every number better: see [What we measured](#what-we-measured).

## Faults that phase 1 left

| Fault | Place |
| --- | --- |
| Turning on the spot, the robot turns 8 to 11 % further than its wheels say ([design note](/physic-ai-for-everyone/project/pai-bot-design/#what-the-simulation-showed)) | Lesson 06 measures and corrects it, lesson 07 replaces it with the gyroscope |
| The simulated gyroscope has no bias | Lesson 07 adds one and removes it again |
| `orientation_covariance` is 0, but the IMU has no orientation. The [message](https://github.com/ros2/common_interfaces/blob/jazzy/sensor_msgs/msg/Imu.msg) and [REP-145](https://www.ros.org/reps/rep-0145.html) ask for -1 in the first element | Lesson 07 corrects the message |
| The covariances of the wheel odometry are 0 too. That is the [default of the controller](https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html). | Lesson 06 sets them, lesson 07 uses them |

## Lesson 06: Odometry and its error

**Goal.** Compute the pose from the two wheel angles. Explain why the error grows without limit, and why a small error in the heading becomes a large error in the position.

**The reader builds** a node that turns `/joint_states` into a pose, and a program that compares it with the true pose from Gazebo. Then they find the wheel separation that fits the turns. The controller has a parameter for it, [`wheel_separation_multiplier`](https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html).

**Automatic check.** Drive once around a rectangle of 3.0 m by 2.5 m. This route played no part in choosing the factor, and all its turns go to the same side.

| Value | Tolerance | Measured |
| --- | --- | --- |
| Uncorrected wheels, position at the end | more than 0.40 m off **[A]** | 0.94 to 1.02 m |
| Corrected with 0.92 **[B]**, position at the end | at most 0.15 m **[B]** | 0.004 to 0.029 m; on two other routes up to 0.065 m |
| Corrected, heading at the end | at most 6° **[B]** | 0.5 to 1.1°; on two other routes up to 3.6° |

**What changed.** The plan first said 0.93, 0.05 m and 1°. We had computed that from recorded wheel angles, on the same drive on which we chose 0.93. When the controller really ran with 0.93, other drives ended 0.12 to 0.15 m and 4.4 to 8.2° off. The right factor depends on the drive, so one factor cannot remove the whole error. The [design note](/physic-ai-for-everyone/project/pai-bot-design/#what-the-odometry-showed) has the measurements.

**Exercises.**

1. Drive the path in the other direction. Predict first on which side of the start the wheels will place the robot.
2. Find the factor again, but only from turns on the spot. Compare it with 0.92 and explain the difference.

**Needs** the wheel angles and the controller of lesson 04, and frames from lesson 02.

## Lesson 07: Sensor fusion

**Goal.** Combine two sensors that are wrong in different ways. Explain what a covariance tells a filter, and why a bias is worse than noise.

**The reader builds** the settings for the `ekf_node` of [`robot_localization`](https://docs.nav2.org/jazzy/configuration_and_development/first_time_robot_setup_guide/odom/setup_robot_localization/). It takes the speed from the wheels and the turn rate from the gyroscope. The filter then publishes `odom` → `base_link`, and the controller stops doing so (`enable_odom_tf: false`). The reader also writes a small node that corrects the IMU message: -1 for the missing orientation, and the bias, measured while the robot stands still, taken away.

The gyroscope gets a bias of 0.01 rad/s **[A]**. Gazebo [picks its sign at random](https://github.com/gazebosim/gz-sensors/blob/gz-sensors8/src/GaussianNoiseModel.cc), so nobody can write the correction into a file.

**Automatic check.** The same path as in lesson 06. The numbers below are from the path around the box and the cylinder, and the controller had no correction of the wheel separation then. Lesson 07 measures them again, with 0.92 in the controller. Until then the tolerances are a target.

| Value | Tolerance | Measured |
| --- | --- | --- |
| Without bias, position at the end | at most 0.05 m **[A]** | 0.015 to 0.016 m |
| Without bias, largest heading error | at most 1° **[A]** | 0.2 to 0.3° |
| With bias, not removed: heading at the end | more than 10° off **[A]** | 17.2 to 17.4° in six runs, 30.1° in one |
| With bias, removed by the node | at most 2° **[A]** | not measured |

**Exercises.**

1. Let the robot move while the node still measures the bias. How wrong is the correction, and how can the node notice that the robot was not standing still?
2. Record the path once and run the filter on the recording twice. Are both results the same? Explain why that matters for an automatic check.

**Needs** the odometry and its covariance from lesson 06, and the IMU from lesson 05.

## Lesson 08: SLAM

**Goal.** Explain how a robot can draw a map and find its place on it at the same time, what an [occupancy grid](https://github.com/ros2/common_interfaces/blob/jazzy/nav_msgs/msg/OccupancyGrid.msg) stores, and what closing a loop does.

**The reader builds** the settings and a launch file for [`slam_toolbox`](https://github.com/SteveMacenski/slam_toolbox/tree/jazzy), a node that drives a fixed path, and a program that compares the map with the world file. They save the map with `map_saver_cli`.

**Automatic check.** The map stays where it is; we do not shift it to fit better.

| Value | Tolerance | Measured (six maps) |
| --- | --- | --- |
| Visible surface with an occupied cell within 0.10 m | at least 95 % **[A]** | 100 % |
| Distance from an occupied cell to the true surface, mean | at most 0.05 m, one cell **[A]** | 0.022 to 0.030 m |
| The same, 95 % of the cells | at most 0.12 m **[A]** | 0.044 to 0.090 m |
| Center of box and cylinder, along x and y | at most 0.06 m off **[A]** | at most 0.040 m |

A map without any error, drawn from the design note, has a mean of 0.024 m. So the mean cannot get much better with cells of 0.05 m.

**Exercises.**

1. Make the map again with a path that only passes the front of the box. Predict which cells stay unknown.
2. Change the cell size to 0.10 m, then to 0.02 m. Compare the errors, the file size and the load.

**Needs** the lidar of lesson 05 and the odometry of lesson 07.

## Lesson 09: Localization

**Goal.** Explain a [particle filter](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/others/configuring_amcl/): many guesses, compared with the scan, and the good ones survive. Tell the difference between "the filter is sure" and "the filter is right".

**The reader builds** a launch file with the map server, AMCL and a [lifecycle manager](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_lifecycle_manager/), and a program that compares the pose in `map` with the true pose.

**Automatic check.** The same path on a saved map.

| Value | Tolerance | Measured |
| --- | --- | --- |
| Position error, mean | at most 0.20 m **[A]** | 0.08 to 0.15 m (15 runs) |
| Position error, largest | at most 0.40 m **[A]** | 0.16 to 0.30 m |
| Heading error, largest, with fused odometry | at most 10° **[A]** | 2.3 to 5.5° |
| Start pose given 0.30 m wrong: error after the path | open | not measured |

**Exercises.**

1. Give AMCL a wrong start pose, 0.30 m beside the true one. How far must the robot drive until the error is small again? Try 1.0 m too.
2. Put the block of lesson 04 into the world, but not into the map. What happens to the pose error, and why does the filter not fail?

**Needs** the map of lesson 08.

## Lesson 10: A goal with Nav2

**Goal.** Name the parts of Nav2 and what each one does: the [planner, the controller and the costmaps](https://docs.nav2.org/jazzy/getting_started/navigation_concepts/navigation_servers/). Send a goal from a program and judge the result with the true pose.

**The reader builds** the settings for the planner (NavFn) and the controller ([Regulated Pure Pursuit](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/controller_plugins/configuring_regulated_pp/)), a launch file, and a program that sends one goal behind the box.

**Automatic check.** Start at the origin, goal at x = 2.60 m, y = 0 m, looking left **[A]**.

| Value | Tolerance | Measured (the six goals reached with the circle) |
| --- | --- | --- |
| Nav2 reports success | yes | yes |
| True distance to the goal | at most 0.45 m **[A]** | 0.17 to 0.33 m |
| Smallest distance between robot and obstacle | at least 0.05 m **[A]** | 0.12 to 0.15 m |
| Simulation time | at most 30 s **[A]** | 9.1 to 10.4 s |

Nav2 itself accepts the goal at [0.25 m](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/controller_server/controller_server_plugins/simple_goal_checker/), measured on the pose that it believes. The error of the localization comes on top. That is why the tolerance on the true distance is larger, and it is the main lesson of this check.

**The shape of the robot matters.** `base_link` is on the wheel axis, and the body reaches 0.23 m behind it but only 0.13 m ahead. NavFn plans for a point. With the exact outline in the global costmap, its path went so close around the corner of the box that one run of three got stuck. The settings now use a circle with a radius of 0.28 m **[A]** there: the distance from the axis to the rear corner, 0.277 m, rounded up. The [tuning guide](https://docs.nav2.org/jazzy/configuration_and_development/tuning_guide/) allows a circle with this kind of planner. The controller still checks the exact outline.

**Exercises.**

1. Put the exact outline back into the global costmap. Send the goal five times and compare the smallest distances.
2. Drop the block of lesson 04 into the way after the robot has started. Which costmap sees it first, and what does the path do?

**Needs** the localization of lesson 09.

## Lesson 11: Behavior trees

**Goal.** Read a [behavior tree](https://docs.nav2.org/jazzy/getting_started/navigation_concepts/behavior_trees/): sequence, fallback, and the [nodes that Nav2 adds](https://docs.nav2.org/jazzy/getting_started/nav2_behavior_trees/nav2_specific_nodes/nav2_specific_nodes/). Explain why recovery belongs in the tree and not in the planner.

**The reader builds** their own tree as an XML file. It follows the [standard tree](https://docs.nav2.org/jazzy/getting_started/nav2_behavior_trees/trees/nav_to_pose_recovery/), but waits before it backs up. A program sends the robot around two goals.

**Automatic check.** A block closes the way and is removed after a while.

| Value | Tolerance | Measured |
| --- | --- | --- |
| Both goals reached, in order | yes | not measured |
| At least one recovery ran | yes | not measured |
| Smallest distance between robot and obstacle | at least 0.05 m **[A]** | not measured |

We have not run a tree of our own yet. The standard tree ran in every goal of the check. In the run that got stuck, it tried its recoveries one after the other and then gave up, as it should.

**Exercises.**

1. Remove the recovery branch. Block the way and compare what the program reports.
2. Add a third goal and a rule: after one failed goal, go home.

**Needs** the goal of lesson 10.

## What we measured

On 2026-12-28, before lesson 06 corrected the controller, in a container with two processor cores and at most 3 GB of memory, without a graphics card. Every run of a series is in the table. The program that measured is not in the repository yet. The path is about 8 m long and goes once around the box and the cylinder.

**Odometry on the path.** Error at the end:

| Source | Position, three runs | Heading, three runs |
| --- | --- | --- |
| Wheels | 0.666, 0.667, 0.670 m | 18.8, 18.9, 18.9° |
| Speed from the wheels, turn from the gyroscope | 0.015, 0.015, 0.016 m | 0.06, 0.02, 0.05° |

**Pose in the map.** "Wheels" and "fused" say which odometry was below it. Three runs each:

| Series | Position error, mean | Position error, largest | Heading error, largest |
| --- | --- | --- | --- |
| SLAM, wheels | 0.037, 0.033, 0.025 m | 0.088, 0.091, 0.060 m | 5.0, 5.6, 5.7° |
| SLAM, fused | 0.050, 0.035, 0.038 m | 0.134, 0.090, 0.093 m | 0.9, 0.6, 0.8° |
| AMCL, wheels, first SLAM map | 0.078, 0.104, 0.087 m | 0.156, 0.210, 0.191 m | 8.5, 7.7, 4.1° |
| AMCL, fused, first SLAM map | 0.114, 0.139, 0.113 m | 0.224, 0.300, 0.220 m | 3.1, 4.9, 2.3° |
| AMCL, fused, first fused SLAM map | 0.136, 0.139, 0.110 m | 0.284, 0.290, 0.214 m | 4.3, 5.5, 4.6° |
| AMCL, wheels, map without errors | 0.123, 0.114, 0.131 m | 0.205, 0.210, 0.241 m | 8.4, 7.1, 6.2° |
| AMCL, fused, map without errors | 0.137, 0.153, 0.149 m | 0.265, 0.288, 0.275 m | 4.7, 3.7, 5.1° |
| AMCL, fused, first SLAM map, 360 beams instead of 60 | 0.110, 0.108, 0.189 m | 0.203, 0.242, 0.454 m | 4.8, 3.4, 5.1° |

Better odometry lowers the heading error, but it does not improve the position. **AMCL is less exact than we expected.** On this short path, the fused odometry alone was off by 0.016 m at most, and AMCL on top of it by up to 0.30 m. A map without errors did not help, and neither did more beams. We do not know the cause yet. One idea to test in lesson 09: the world has only three obstacles, so most rays hit nothing and give the filter little to compare. The tolerances of lesson 09 are therefore wide.

With a bias of 0.01 rad/s, the heading was off by 17° after about 30 s, as the multiplication says. One of the seven runs ended at 30°, and we do not know why.

**One goal behind the box:**

| Series | Reached | True distance to the goal | Smallest distance to an obstacle | Simulation time | Real time |
| --- | --- | --- | --- | --- | --- |
| Wheels, exact outline | **no**, yes, yes | 0.45, 0.21, 0.21 m | 0.023, 0.088, 0.110 m | 24.5, 9.6, 9.5 s | 46, 20, 20 s |
| Wheels, circle | yes, yes, yes | 0.18, 0.18, 0.18 m | 0.130, 0.136, 0.137 m | 9.9, 9.5, 9.6 s | 21, 19, 18 s |
| Fused, circle | yes, yes, **did not start**, yes | 0.20, 0.33, -, 0.17 m | 0.151, 0.131, -, 0.119 m | 9.4, 9.1, -, 10.4 s | 25, 21, -, 24 s |

No run touched an obstacle.

**Two things failed under load.** Both need a guard in the lessons:

- `map_saver_cli` gave up once in six maps. It waits [2 s](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/map_server/configuring_map_saver/) for the map, and that was too short. With 20 s it worked in all three later runs.
- One start of Nav2 hung. The answer of AMCL to the lifecycle manager was lost, and the manager waited for it without end. A lesson must limit this wait and start again.

**Load.** Peak of the whole container, simulation included:

| Check | Memory, peak | Processor | Simulation speed | Time for one check |
| --- | --- | --- | --- | --- |
| Odometry | 0.90 GiB in the first run, then 0.70 GiB | 2.0 cores, all it may use | 0.71 to 0.85 of real time | 42 to 54 s |
| SLAM | 0.70 GiB | 2.0 cores | 0.61 to 0.82 | 53 to 70 s |
| AMCL | 0.70 GiB | 2.0 cores | 0.61 to 0.77 | 49 to 64 s |
| Nav2 | 0.70 GiB | 2.0 cores | 0.37 to 0.53 | 33 to 62 s |

The processor was the limit everywhere, also without SLAM or Nav2. So the numbers do not show how much the new programs need by themselves. Other work ran on the same computer at that time.

## Packages in the image

The development image gets `slam_toolbox` and ten parts of Nav2: `nav2_amcl`, `nav2_behaviors`, `nav2_bt_navigator`, `nav2_controller`, `nav2_lifecycle_manager`, `nav2_map_server`, `nav2_navfn_planner`, `nav2_planner`, `nav2_regulated_pure_pursuit_controller` and `nav2_simple_commander`.

| Choice | More disk space |
| --- | --- |
| These packages, installed on top of the old image | 0.31 GB measured |
| `nav2_bringup` and `slam_toolbox` instead | 0.53 GB, as `apt` reports it |

The whole image grows from 5.30 to 6.04 GB (compressed: 1.16 to 1.32 GB). Part of that is not from the new packages: a new build also takes newer versions of everything else.

We leave out `nav2_bringup`, because it also installs other robots, planners and controllers that the course does not use. The lessons write their own launch files instead.

## Time in CI

`ci-ros` stops after 60 minutes. The last run on `main` took 4.4 minutes. After earlier changes to the image, runs took 5 to 8.5 minutes. Six more lessons with one check of about one minute each, and the same again in `just test`, add roughly 12 minutes. This is an estimate, not a measurement.

## Out of scope

- New numbers for the body of the robot.
- Cameras and depth. They belong to phase 3.
- Other planners and controllers, and docking.
