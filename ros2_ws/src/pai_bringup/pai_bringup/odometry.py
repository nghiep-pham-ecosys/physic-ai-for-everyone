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

"""From wheel angles to a pose, and how far a pose is off. Plain Python, no ROS needed."""

from collections import namedtuple
import math

Pose = namedtuple('Pose', 'x y yaw')


def advance(pose, left, right, separation):
    """
    Return the pose after each wheel rolled a short way. Meters and radians.

    The middle of the axle moves by the mean of both ways. The robot turns by their
    difference, divided by the distance between the wheels.
    """
    forward = (left + right) / 2
    turn = (right - left) / separation
    # During a short step, the heading halfway is close to the mean heading.
    heading = pose.yaw + turn / 2
    return Pose(
        pose.x + forward * math.cos(heading),
        pose.y + forward * math.sin(heading),
        pose.yaw + turn)


def seen_from(start, pose):
    """Return the pose as seen from the start pose: the way since the start."""
    dx, dy = pose.x - start.x, pose.y - start.y
    cos_yaw, sin_yaw = math.cos(start.yaw), math.sin(start.yaw)
    return Pose(
        dx * cos_yaw + dy * sin_yaw,
        -dx * sin_yaw + dy * cos_yaw,
        math.remainder(pose.yaw - start.yaw, math.tau))


def difference(a, b):
    """Return the distance between two poses and the angle between them, both positive."""
    return math.hypot(a.x - b.x, a.y - b.y), abs(math.remainder(a.yaw - b.yaw, math.tau))


def between(first, second, share):
    """Return the pose at a share from 0 to 1 of the way between two poses close in time."""
    turn = math.remainder(second.yaw - first.yaw, math.tau)
    return Pose(
        first.x + share * (second.x - first.x),
        first.y + share * (second.y - first.y),
        first.yaw + share * turn)
