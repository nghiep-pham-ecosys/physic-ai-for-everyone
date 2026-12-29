# Copyright 2026 Nghiep Pham
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""The test drive of lesson 06, and how to steer along it. Plain Python, no ROS needed."""

import math

# Corners in meters, seen from the start: once around a rectangle, all turns to the left.
# The source of every number here is the design note on the site: project/pai-bot-design.
LENGTH, WIDTH = 3.0, 2.5
ROUTE = [(0.0, WIDTH), (-LENGTH, WIDTH), (-LENGTH, 0.0), (0.0, 0.0)]

# The same corners the other way round. The first one would be exactly behind the robot, and
# chance would decide which way it turns. A little to the right, it always turns right.
SHIFT = 0.3
OTHER_DIRECTION = [(-LENGTH, -SHIFT), (-LENGTH, WIDTH), (0.0, WIDTH), (0.0, 0.0)]

SPEED = 0.3      # m/s
TURN_RATE = 1.0  # rad/s
GAIN = 2.0       # rad/s for each radian of heading error
REACHED = 0.08   # m
FACING = 0.01    # rad
STALE = 0.2      # s; a true pose older than this must not steer


def turn_towards(pose, heading):
    """Return the turn rate that brings the robot to a heading."""
    error = math.remainder(heading - pose.yaw, math.tau)
    return max(-TURN_RATE, min(TURN_RATE, GAIN * error))


def steer(pose, corner):
    """Return (speed, turn rate) towards a corner, or None if the robot is there."""
    dx, dy = corner[0] - pose.x, corner[1] - pose.y
    if math.hypot(dx, dy) < REACHED:
        return None
    heading = math.atan2(dy, dx)
    # Slow down when the corner is not straight ahead; stand still when it is behind.
    return SPEED * max(0.0, math.cos(heading - pose.yaw)), turn_towards(pose, heading)


def follow(route):
    """
    Drive the route: receive a pose, give back a command, until the robot is home.

    This is a generator. Send it the newest pose; it yields (speed, turn rate).
    """
    pose = yield 0.0, 0.0
    for corner in route:
        while (command := steer(pose, corner)) is not None:
            pose = yield command
    # Turn back to the heading of the start.
    while abs(math.remainder(pose.yaw, math.tau)) > FACING:
        pose = yield 0.0, turn_towards(pose, 0.0)
