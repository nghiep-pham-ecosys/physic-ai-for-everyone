---
title: 'Design note: pai_bot'
description: Every number of the course robot, where it comes from, and the checks it passes.
---

This note holds every number of `pai_bot`, the course robot, and of the world it drives in. The description in `ros2_ws/src/pai_description/urdf/pai_bot.urdf.xacro` uses these numbers and no others. So do the world, the controllers, the friction and the sensors in `ros2_ws/src/pai_bringup`. `just test` compares the files with this note and fails if they differ.

[Lesson 03](/physic-ai-for-everyone/lessons/03-robot-description/) builds the robot from this note. [Lesson 04](/physic-ai-for-everyone/lessons/04-gazebo-world/) builds the world and drives the robot in it. [Lesson 05](/physic-ai-for-everyone/lessons/05-simulated-sensors/) adds the sensors. [Lesson 06](/physic-ai-for-everyone/lessons/06-odometry/) corrects the odometry.

Units are meters and kilograms. Frames follow [REP-103](https://www.ros.org/reps/rep-0103.html): x forward, y left, z up. The origin is `base_link`, halfway between the centers of the two drive wheels.

## Approved numbers

The project owner approved these on 2026-12-28.

| Name | Value | Unit | Meaning |
| --- | --- | --- | --- |
| `body_length` | 0.36 | m | Body box, along x |
| `body_width` | 0.24 | m | Body box, along y |
| `body_height` | 0.10 | m | Body box, along z |
| `body_mass` | 3.0 | kg | Body box |
| `wheel_radius` | 0.05 | m | Each drive wheel |
| `wheel_thickness` | 0.03 | m | Each drive wheel, along its axle |
| `wheel_separation` | 0.28 | m | Between the centers of the two wheels |
| `wheel_mass` | 0.2 | kg | Each drive wheel |
| `caster_radius` | 0.025 | m | Caster ball |
| `caster_mass` | 0.1 | kg | Caster ball |
| `caster_x` | -0.14 | m | Caster center, behind the wheel axis |
| `mount_x` | 0.10 | m | Sensor mount, ahead of the wheel axis and on top of the body |

The drive is approved too: in lesson 04, `ros2_control` turns the wheels in Gazebo. Its limits are under [Chosen numbers for the simulation](#chosen-numbers-for-the-simulation).

## Chosen numbers

Claude chose these while writing the lesson. The owner approved them on 2026-12-28, after the lesson was written.

| Name | Value | Unit | Reason |
| --- | --- | --- | --- |
| `body_x` | -0.05 | m | Body center, behind the wheel axis. Centered on the axis, the robot tips forward when it brakes gently (see below) |
| `mount_side` | 0.04 | m | Length and width of the mount: a small square that stays on the body, which ends 0.03 m ahead of the center of the mount |
| `mount_height` | 0.02 | m | A low block, so that it hardly raises the center of mass |
| `mount_mass` | 0.05 | kg | The mount is a link, so it needs a mass. This one is 1.4 % of the robot |

Three choices have no number of their own:

- **Height of the body.** Its underside is level with the top of the caster ball. The body then touches neither the ground nor the inside of the ball.
- **Solid shapes.** Body and mount are solid boxes, the wheels solid cylinders and the caster a solid sphere, each with its mass spread evenly. A real robot has a battery and motors in certain places, so its center of mass will differ.
- **A fixed caster.** The ball does not turn; it slides. A simulation needs low friction there.

## Chosen numbers for the simulation

Claude chose these too, before writing lesson 04. The owner approved them on 2026-12-28, after the lesson was written. Positions are measured from the place where the robot starts, with x straight ahead of it.

The world, in `worlds/pai_world.sdf`:

| Name | Value | Unit | Reason |
| --- | --- | --- | --- |
| `physics_step` | 0.001 | s | Time between two physics steps. It is the value in the Gazebo examples, and gives ten steps for each control step |
| `real_time_factor` | 1.0 | - | Simulation time runs as fast as the clock on the wall, if the computer keeps up |
| `ground_size` | 10 | m | Side of the ground as it is drawn. The ground that the robot touches has no edge |
| `ground_friction` | 1.0 | - | High, so that the wheels grip. This is the hard case for tipping, which needs at least 0.48 (see below) |
| `obstacle_height` | 0.50 | m | All three obstacles. Well above the sensor mount, 0.15 m above the ground, so that a sensor there can see them in lesson 05 |
| `box_side` | 0.40 | m | Wider than the robot (0.31 m over the wheels), so that the robot cannot slip past a corner when it drives straight at the box |
| `box_x` | 2.00 | m | Center of the box, straight ahead. It leaves 1.67 m to drive, enough to reach full speed and stop |
| `cylinder_radius` | 0.15 | m | A round shape of about the size of the robot |
| `cylinder_x` | 1.00 | m | Center of the cylinder |
| `cylinder_y` | 1.00 | m | On the left, clear of the straight path |
| `wall_length` | 3.00 | m | Along x, longer than the drive to the box |
| `wall_thickness` | 0.10 | m | Thick enough to be a solid obstacle at any physics step used here |
| `wall_x` | 1.00 | m | Center of the wall |
| `wall_y` | -1.00 | m | On the right, clear of the straight path. Left and right look different, so a mirrored sensor or a wrong sign shows |

The robot in the simulator, in `urdf/pai_bot_sim.urdf.xacro`:

| Name | Value | Unit | Reason |
| --- | --- | --- | --- |
| `wheel_friction` | 1.0 | - | The same as the ground |
| `caster_friction` | 0.01 | - | Nearly none. The ball does not turn, so it has to slide. With 32 % of the weight on it, it holds the robot back with about 0.1 N |

The controllers, in `config/controllers.yaml`:

| Name | Value | Unit | Reason |
| --- | --- | --- | --- |
| `max_speed` | 0.50 | m/s | Forward and in reverse. Below walking pace; the robot stops from it in 0.125 m |
| `max_accel` | 1.00 | m/s² | Speeding up and braking, in both directions. Less than a quarter of the braking limit of 4.58 m/s², because that limit assumes a flat floor and a rigid robot with evenly spread mass |
| `max_turn_rate` | 1.50 | rad/s | A full turn in about 4 s |
| `max_turn_accel` | 3.00 | rad/s² | Full turn rate after 0.5 s, the time that `max_speed` takes too. At a wheel it adds 3.00 · 0.14 = 0.42 m/s² |
| `control_rate` | 100 | Hz | A command changes by at most 0.01 m/s between two control steps |
| `odom_rate` | 50 | Hz | The default of the controller: a new position every 0.01 m at full speed |
| `command_timeout` | 0.50 | s | The default of the controller. Without a new command for this long, the robot brakes |

Wheel radius and wheel separation are missing here on purpose. The launch file reads them from the description and passes them to the controller, so there is no second copy.

## Chosen numbers for the sensors

Claude chose these while writing lesson 05. The owner approved them on 2026-12-28, after the lesson was written. None of them is from the data sheet of a real sensor. They are round numbers that suit this robot and this world.

The robot with sensors is `urdf/pai_bot_sensors.urdf.xacro`. The lidar:

| Name | Value | Unit | Reason |
| --- | --- | --- | --- |
| `lidar_z` | 0.04 | m | Height of the scan above the frame `sensor`. That is 0.02 m above the mount, which leaves room for a housing. Level with the frame itself, the rays would graze the top of the body |
| `lidar_rate` | 10 | Hz | Scans per second. At full speed the robot moves 0.05 m between two scans, which is small next to its length of 0.36 m |
| `lidar_samples` | 360 | - | Rays in one full turn, so one per degree. One ray points straight ahead, and no direction is measured twice |
| `lidar_min_range` | 0.10 | m | The lidar cannot measure closer than this. It is less than the distance to the outer side of a wheel, 0.155 m, so the lidar can see everything beside the wheels. Ahead there is a blind strip (see below) |
| `lidar_max_range` | 8.0 | m | About three times the distance to the furthest corner of an obstacle, 2.7 m from the start. Directions without an obstacle still read "nothing" |
| `lidar_noise` | 0.01 | m | Standard deviation of each range. Large enough to see in the data, and small next to the robot |

The IMU sits in the mount, in the frame `sensor`:

| Name | Value | Unit | Reason |
| --- | --- | --- | --- |
| `imu_period` | 0.007 | s | Time between two measurements, about 143 per second. It must not fit into the 0.010 s of a control step (see below) |
| `gyro_noise` | 0.005 | rad/s | Standard deviation on each axis. 0.3 % of `max_turn_rate`: visible at rest, small in a turn |
| `accel_noise` | 0.05 | m/s² | Standard deviation on each axis. 5 % of `max_accel` |

Four choices have no number of their own:

- **No shape and no mass.** The lidar is only a frame, `lidar_link`. So the mass of the robot and its braking limit stay as they are. A real lidar is a weight high on the robot, and the braking limit would have to be computed again.
- **No orientation from the IMU.** The simulator could report the exact orientation, without any error. A real IMU has to estimate it. So it is turned off, and the topic is called `imu/data_raw`, the name that [REP-145](https://www.ros.org/reps/rep-0145.html) gives to data without an orientation.
- **No bias.** The noise has a mean of zero. A real gyroscope also has a small error that changes slowly. The lesson about state estimation can add one.
- **Quality of service.** The bridge publishes with the default settings, and subscribers use the sensor data profile, as [REP-2003](https://www.ros.org/reps/rep-2003.html) asks.

### Why the IMU does not run at 100 Hz

The controller changes the wheel speed 100 times per second. The simulated wheel then follows within about 0.002 s and keeps its speed for the other 0.008 s. So the robot speeds up in small jerks of up to 6.5 m/s², which average to 1 m/s². The simulated accelerometer does not average. It reports what happens at one instant.

At 100 Hz it looks at the same moment of every control step. In a test that moment was always between two jerks, and the robot reached full speed while its accelerometer showed zero. With 0.007 s, the measurements fall on each millisecond of the control step in turn. Single values then jump, but their average is right.

## Chosen numbers for the odometry

Claude worked these out for lesson 06. They describe the simulated robot on a flat floor and say nothing about a real one.

The owner approved the numbers in this table on 2026-12-29:

| Name | Value | Unit | Reason |
| --- | --- | --- | --- |
| `separation_factor` | 0.92 | - | `wheel_separation_multiplier` of the controller. A compromise: the best factor depends on the drive (see [What the odometry showed](#what-the-odometry-showed)) |
| `corrected_position` | 0.15 | m | With the factor, the largest position error at the end of the test drive. Fixed before we drove with 0.92 |
| `corrected_heading` | 6 | degrees | The same for the heading |
| `pose_variance_xy` | 0.0011 | m² | Position, along x and along y. Mean squared error over six drives; its root is 0.033 m |
| `pose_variance_yaw` | 0.0010 | rad² | Heading, from the same drives; its root is 0.032 rad |
| `twist_variance_x` | 0.0001 | m²/s² | Forward speed. Measured 0.000091, rounded up |
| `twist_variance_yaw` | 0.0011 | rad²/s² | Turn rate; its root is 0.033 rad/s |
| `other_variance` | 0.000001 | m², rad² and the same per s² | Height, tilt, sideways speed and their rates. Not a fit: the tests of lesson 04 hold height and tilt to 0.001 |

These come from the approved plan of phase 2 and from the task of lesson 06:

| Name | Value | Unit | Reason |
| --- | --- | --- | --- |
| `uncorrected_position` | 0.40 | m | Without the factor, the test drive must end further off than this. Otherwise it would not show the problem |
| `same_position` | 0.01 | m | Largest distance between the node of the lesson and the controller, with the same factor. At the end, and also on the way: the route is closed, so a node that mirrors the way would end in the right place too |

Claude chose these while writing the lesson. The owner approved them on 2026-12-29, after the lesson was written:

| Name | Value | Unit | Reason |
| --- | --- | --- | --- |
| `route_length` | 3.0 | m | The test drive is a rectangle to the left and behind the start, clear of all obstacles. This is its side along x |
| `route_width` | 2.5 | m | Its side along y. All turns go to the same side, so their errors add up |
| `route_shift` | 0.3 | m | Driven the other way round, the first corner would be exactly behind the robot, and chance would decide which way it turns. This far to the right, it always turns right |
| `route_speed` | 0.30 | m/s | The speed of the earlier checks, well below `max_speed` |
| `route_turn_rate` | 1.0 | rad/s | Below `max_turn_rate`, so that the limits of the controller do not matter |
| `route_gain` | 2.0 | 1/s | Turn rate for each radian of heading error |
| `route_reached` | 0.08 | m | The robot heads for the next corner when it is this close to one |
| `route_facing` | 0.01 | rad | At the end, the robot turns until it faces its first direction this closely |
| `route_stale` | 0.2 | s | Without a newer true pose for this long, the robot stops and waits. In this time it drives 0.06 m, less than `route_reached`, so it cannot miss a corner. The comparison leaves out longer gaps |

Claude chose these while writing and reviewing the lesson. The owner approved them on 2026-12-29:

| Name | Value | Unit | Reason |
| --- | --- | --- | --- |
| `home_position` | 0.10 | m | The true drive must end this close to its start. Otherwise the report is about a part of the drive. A little more than `route_reached` |
| `home_heading` | 2 | degrees | The same for the heading. `route_facing` is 0.6°, and the robot turns a little further while it stops |
| `drive_limit` | 240 | s | Real time for one drive. It takes about 50 s, and a busy computer needs longer |
| `compare_moved` | 0.01 | m, rad | A robot that moves or turns less than this stands still |
| `compare_still` | 1.0 | s | The robot must stand still for this long before the comparison ends, and no `drive_route` may be running |
| `compare_late` | 5.0 | s | So long the comparison waits for the last messages of an odometry. After that, it reports an error instead of a result |
| `spot_turn_rate` | 1.0 | rad/s | Exercise 2: the same as `route_turn_rate` |
| `spot_settle` | 1.0 | s | Exercise 2: time to come to rest. From `spot_turn_rate` it takes 0.33 s at `max_turn_accel` |

**What the variances do not cover.** They are the same at every moment, but the error of the pose grows while the robot drives. The errors are also mostly systematic: they repeat from run to run instead of jumping around zero. And they were measured at one speed, on drives of about 6 to 11 m. Read them as rough values.

## Frames

- **`base_link` is on the wheel axis.** [REP-105](https://www.ros.org/reps/rep-0105.html) allows any place on the base. A robot with two drive wheels turns about a point on this axis, so the wheels and the odometry are simplest from here.
- **The body is its own link, `body_link`.** `base_link` is the root and has no mass. The parser behind `robot_state_publisher` [warns when the root link has an inertia](https://github.com/ros/kdl_parser/blob/jazzy/kdl_parser/src/kdl_parser.cpp) and advises an extra link.
- **There is no `base_footprint`.** [REP-120](https://www.ros.org/reps/rep-0120.html) defines that frame for humanoid robots, as the position on the floor below a base that sways. The base of `pai_bot` stays 0.05 m above a flat floor, and nothing in the course needs a second frame there.
- **`sensor` is the frame of the mount.** It lies on top of the body, in the middle of the underside of the mount. The IMU measures there.
- **`lidar_link` is the point from which the lidar measures.** It is `lidar_z` above `sensor`, with the same directions. Only the robot with sensors has it.

## Derived numbers

`just test` computes these from the expanded description and compares them with this table.

| Name | Value | Unit | Meaning |
| --- | --- | --- | --- |
| `body_bottom_height` | 0.050 | m | Underside of the body above the ground: caster diameter, and also the height of the wheel axis |
| `body_top_height` | 0.150 | m | Top of the body above the ground |
| `wheel_clearance` | 0.005 | m | Gap between the body and each wheel: (0.28 - 0.03 - 0.24) / 2 |
| `total_mass` | 3.55 | kg | All links |
| `com_x` | -0.0448 | m | Center of mass, behind the wheel axis |
| `com_height` | 0.0931 | m | Center of mass above the ground |
| `caster_share` | 0.320 | - | Share of the weight on the caster at rest: 0.0448 / 0.14 |
| `brake_limit` | 4.72 | m/s² | Braking deceleration at which the robot starts to tip forward |
| `brake_limit_with_wheels` | 4.58 | m/s² | The same, with the spin of the wheels included |
| `centered_com_x` | -0.0025 | m | Center of mass if `body_x` were 0 |
| `centered_brake_limit` | 0.27 | m/s² | Braking limit if `body_x` were 0 |

### How the braking limit is computed

When the robot brakes, weight moves from the caster to the wheels. It starts to tip when the caster carries nothing. At that moment, gravity and braking balance about the line where the wheels touch the ground:

```text
g · d = a · h        so   a = g · d / h = 9.81 · 0.0448 / 0.0931 = 4.72 m/s²
```

Here `d` is the distance of the center of mass behind the axis and `h` its height above the ground.

The assumptions:

- The floor is flat and level, and the robot drives straight ahead.
- The robot is rigid, and `g` is 9.81 m/s².
- The tires do not slip. Reaching the limit takes a friction coefficient of at least `d / h` = 0.48. With less grip, the wheels slide before the robot tips.
- `brake_limit` ignores the spin of the wheels. Slowing that spin also tips the robot forward. It lowers the limit by 3 %, to `brake_limit_with_wheels`.

The same limit applies when the robot speeds up in reverse. With the body centered on the axis, the limit is only 0.27 m/s². That is why the body sits 0.05 m further back.

## Derived numbers for the simulation

`just test` computes these from the files too.

| Name | Value | Unit | Meaning |
| --- | --- | --- | --- |
| `brake_margin` | 4.6 | - | `brake_limit_with_wheels` divided by `max_accel` |
| `grip_needed` | 0.10 | - | Friction coefficient that braking at `max_accel` takes: 1.00 / 9.81. The wheels have ten times as much |
| `stop_distance` | 0.125 | m | From full speed to standstill: 0.50² / (2 · 1.00) |
| `timeout_distance` | 0.375 | m | The longest way without a new command, at full speed: 0.50 · 0.50, then `stop_distance` |
| `free_path` | 1.67 | m | From the front of the body to the front of the box, at the start |

## Derived numbers for the sensors

`just test` computes these as well. The distances are measured from the lidar, with the robot at the start.

| Name | Value | Unit | Meaning |
| --- | --- | --- | --- |
| `scan_height` | 0.190 | m | Height of the scan above the ground. All obstacles are 0.50 m high, so the lidar sees them |
| `box_distance` | 1.70 | m | Straight ahead, to the box |
| `wall_distance` | 0.95 | m | To the right, to the wall. It is the nearest obstacle |
| `blind_strip` | 0.07 | m | Ahead of the body, closer than `lidar_min_range`: 0.10 - (0.13 - 0.10) |
| `scan_travel` | 0.05 | m | Way between two scans at full speed |
| `scan_turn` | 8.6 | degrees | Turn between two scans at full turn rate |
| `ray_gap` | 0.030 | m | Distance between two rays at the box. A thinner obstacle can stay unseen there |

## Checks

| Check | Result |
| --- | --- |
| Wheels and caster stand on the same ground | Yes, 0.05 m below `base_link` |
| The body clears the ground | Yes, by 0.05 m |
| The body does not cut into the caster | Yes, they touch at one point |
| The body clears the wheels | Yes, by 0.005 m on each side |
| The caster is under the body | Yes, the body reaches from 0.23 m behind the axis to 0.13 m ahead |
| The mount stays on the body | Yes, it ends 0.12 m ahead of the axis |
| The robot leans on its caster at rest | Yes, with 32 % of its weight |

These checks are arithmetic. The next part compares them with the simulator.

## What the simulation showed

Measured on 2026-12-28 in the development image, with Gazebo Harmonic and its default physics engine. The simulated floor is flat and the simulated robot is rigid, so this says nothing yet about a real robot.

`just test` repeats these on every run:

| Check | Result |
| --- | --- |
| The robot does not tip at the chosen limits | From 0.50 m/s, braking at 1.00 m/s², it pitches by less than 0.1° |
| The controller keeps the limits | Asked for 2.0 m/s, the robot drives at 0.50 m/s, and gets there at 1.00 m/s² |
| The wheels stay 0.005 m clear of the body | The gap is constant while the robot drives, brakes and turns |
| The robot stops by itself | Without a new command, it stops within `timeout_distance` |

The gap is measured from the positions of the links, not from contacts. Gazebo does not report a contact between two links that share a joint: with wheels made so thick that they cut 0.0025 m into the body, it reported none, even with self-collision turned on. So the simulator would not warn about a gap that is too small.

These were measured once:

- **The braking limit is real.** With higher limits in the controller, the robot braked from 0.50 m/s and pitched forward by at most:

  | Braking | 4.0 m/s² | 4.4 m/s² | 4.8 m/s² | 5.5 m/s² | 20 m/s² |
  | --- | --- | --- | --- | --- | --- |
  | Largest pitch | 0.04° | 0.14° | 0.71° | 1.54° | 4.35° |

  The caster starts to lift between 4.4 and 4.8 m/s². The calculation says 4.58 m/s². From 0.50 m/s the robot fell back on its caster each time.
- **The caster friction works.** With wheels that have no grip, and gravity tilted by 5°, the robot slid at 0.823 m/s². The calculation, with 32 % of the weight on the caster, gives 0.824 m/s². With a caster friction of 0.05 it was 0.698 m/s² against 0.699 m/s².
- **The robot turns further than its odometry says.** Turning on the spot, the true angle was 8 to 11 % larger than the angle from the wheels. With wheels only 0.002 m thick, the two were equal. The controller assumes that each wheel touches the ground at its center, and a wide wheel does not have to. Driving straight is not affected: after 1 m the two differ by less than 0.001 m. All of this was measured before the controller got its `separation_factor`. Lesson 06 corrects most of the turn error.

## What the odometry showed

Measured on 2026-12-29 in the development image, with the true pose from Gazebo steering the robot. `just test` repeats the drive around the rectangle and the turns on the spot.

**With `separation_factor` 0.92 in the controller**, on three routes that had no part in choosing it. Error at the end:

| Route | Position, two runs | Heading, two runs | Without the factor, one run |
| --- | --- | --- | --- |
| Rectangle, 11 m, few turns | 0.022, 0.029 m | 1.0, 1.1° | 0.944 m, 25.9° |
| Zigzag, twelve short legs | 0.064, 0.065 m | 3.6, 3.6° | 0.584 m, 30.2° |
| Figure eight around cylinder and box | 0.058, 0.060 m | 1.4, 1.5° | 0.678 m, 1.8° |

On the way, the largest errors were 0.117 m and 5.0°. The finished lesson then drove the rectangle again: 0.004 to 0.016 m and 0.5 to 0.7° with the factor, 1.01 to 1.02 m without it. The other way round it was 0.030 m and 1.1°.

**The driver needs a fresh true pose.** One drive of the lesson ended 0.210 m off, more than the limit. For some seconds the program had no new pose from Gazebo and drove past a corner, so the robot took another way with an extra turn. We do not know why the messages were missing. We cut them for 6 s on purpose and got the same kind of failure. Since then the robot stops after `route_stale`, and the same cut no longer matters.

**The best factor depends on the drive.** The first plan used 0.93. It fitted one recorded drive to 0.01 m. With 0.93 really in the controller, other drives around the box and the cylinder ended 0.12 to 0.15 m and 4.4 to 8.2° off. For ten such drives, the factor with the smallest heading error lay between 0.909 and 0.930. In steady turns, on the spot or in an arc, the wheels reported 0.89 to 0.90 of the true angle. While the turn rate changed at low speed, they reported up to all of it. So every drive mixes these in its own way, and no single factor removes the whole error.

**A factor from turns on the spot is too small for a route.** Exercise 2 finds 0.898. With 0.90, computed from the recorded wheel angles, the ten drives around the box and the cylinder would have ended 0.16 to 0.31 m off.

**A closed route hides a mirrored way.** We swapped the two wheels in the node of the lesson on purpose. On the way, it was up to 5.2 m away from the controller, and at the end it was in the right place. So the two are compared over the whole drive.

**We do not know the cause for certain.** A possible one: in a steady turn, the wide wheels may stand on their inner edges. Those are 0.25 m apart, and 0.25 / 0.28 = 0.893. We tried to measure where the wheels touch the ground, but got no contact data from the simulator.

**The figure eight hides the error.** Its left and right turns cancel. Without the factor, its heading was only 1.8° off at the end, and its position 0.68 m. So the test drive turns to one side only.

## What the simulated sensors showed

Measured on 2026-12-28 in the development image, on a processor without a graphics card (`GL_RENDERER` is `llvmpipe`). `just test` repeats these on every run:

| Check | Result |
| --- | --- |
| Every lidar ray matches the world | All 360 rays, before and after a drive. Rays that pass the edge of an obstacle are left out, because both answers are right there |
| The noise is the one that was asked for | The scatter of the ranges is `lidar_noise`. The IMU has `gyro_noise` and `accel_noise` on each axis |
| The IMU at rest | No turning, and 9.8 m/s² upwards |
| The accelerometer feels the drive | Acceleration, added up over time, gives the change of speed: 0.5 m/s, within 0.11 m/s on average over four changes |
| The gyroscope is right about the turn | It agrees with the true angle better than the wheels do |

These were measured once or twice:

- **Three answers for one turn.** Before lesson 06 corrected the controller: after 1 rad/s for 2 s, the wheels said 1.980 rad, the gyroscope 2.172 rad, and Gazebo 2.173 rad.
- **The ranges have a small error besides the noise.** Gazebo reads them from an image. Averaged over 40 scans, rays that hit a surface squarely were off by less than 0.01 m. Rays that graze the far end of the wall were off by up to 0.03 m.
- **The jerks make the accelerometer inexact.** In 48 changes of speed by 0.5 m/s, the added acceleration was off by 0.044 m/s (standard deviation) and by 0.12 m/s at most. The IMU noise alone would give about 0.004 m/s.
- **Very close obstacles disappear.** A block 0.08 m ahead of the lidar gave `-inf`, as [REP-117](https://www.ros.org/reps/rep-0117.html) asks. At 0.03 m, where the robot touches it, most rays gave `inf`, as if the way were free. A program must not rely on `-inf` to notice a contact.
- **Starting takes longer.** Gazebo pauses the simulation for some seconds while it prepares to draw. In one of the first runs this took longer than the 5 s that a controller has to start, and the robot had no drive. The launch file now allows 30 s.
