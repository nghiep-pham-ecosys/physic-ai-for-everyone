---
title: 'Design note: pai_bot'
description: Every number of the course robot, where it comes from, and the checks it passes.
---

This note holds every number of `pai_bot`, the course robot. The description in `ros2_ws/src/pai_description/urdf/pai_bot.urdf.xacro` uses these numbers and no others. `just test` compares the two and fails if they differ.

[Lesson 03](/physic-ai-for-everyone/lessons/03-robot-description/) builds the robot from this note.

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

The drive is approved too: in lesson 04, `ros2_control` turns the wheels in Gazebo. This note does not cover it.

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

These checks are arithmetic. Nothing has been simulated yet; lesson 04 does that.
