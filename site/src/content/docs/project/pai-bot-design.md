---
title: 'Design note: pai_bot'
description: Every number of the course robot, where it comes from, and the checks it passes.
---

This note holds every number of `pai_bot`, the course robot, and of the world it drives in. The description in `ros2_ws/src/pai_description/urdf/pai_bot.urdf.xacro` uses these numbers and no others. So do the world, the controllers and the friction in `ros2_ws/src/pai_bringup`. `just test` compares the files with this note and fails if they differ.

[Lesson 03](/physic-ai-for-everyone/lessons/03-robot-description/) builds the robot from this note. [Lesson 04](/physic-ai-for-everyone/lessons/04-gazebo-world/) builds the world and drives the robot in it.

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

Claude chose these while writing the lesson. They are **not part of the approved list**, and the owner can change them.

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

Claude chose these too, before writing lesson 04. They are **not part of the approved list**, and the owner can change them. Positions are measured from the place where the robot starts, with x straight ahead of it.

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

## Frames

- **`base_link` is on the wheel axis.** [REP-105](https://www.ros.org/reps/rep-0105.html) allows any place on the base. A robot with two drive wheels turns about a point on this axis, so the wheels and the odometry are simplest from here.
- **The body is its own link, `body_link`.** `base_link` is the root and has no mass. The parser behind `robot_state_publisher` [warns when the root link has an inertia](https://github.com/ros/kdl_parser/blob/jazzy/kdl_parser/src/kdl_parser.cpp) and advises an extra link.
- **There is no `base_footprint`.** [REP-120](https://www.ros.org/reps/rep-0120.html) defines that frame for humanoid robots, as the position on the floor below a base that sways. The base of `pai_bot` stays 0.05 m above a flat floor, and nothing in the course needs a second frame there.
- **`sensor` is the frame of the mount.** It lies on top of the body, in the middle of the underside of the mount.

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
- **The robot turns further than its odometry says.** Turning on the spot, the true angle was 8 to 11 % larger than the angle from the wheels. With wheels only 0.002 m thick, the two were equal. The controller assumes that each wheel touches the ground at its center, and a wide wheel does not have to. Driving straight is not affected: after 1 m the two differ by less than 0.001 m. The turn error matters for the odometry lessons in P2.
