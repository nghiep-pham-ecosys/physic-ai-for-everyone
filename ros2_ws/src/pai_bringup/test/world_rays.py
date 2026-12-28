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

"""What a perfect lidar would see: rays against the obstacles of the design note."""

import math

from files import note_numbers

NUMBERS = note_numbers('Chosen numbers for the simulation')


def _circle(ray, center, radius):
    """Return the distance along a ray to a circle; inf if the ray misses it."""
    (x, y, angle), (cx, cy) = ray, center
    dx, dy = math.cos(angle), math.sin(angle)
    along = (cx - x) * dx + (cy - y) * dy
    beside = (cx - x) * dy - (cy - y) * dx
    if along < 0 or abs(beside) > radius:
        return math.inf
    return along - math.sqrt(radius**2 - beside**2)


def _rectangle(ray, center, sides):
    """Return the distance along a ray to a rectangle whose sides are parallel to x and y."""
    x, y, angle = ray
    enter, leave = 0.0, math.inf
    for start, slope, middle, side in [
            (x, math.cos(angle), center[0], sides[0]), (y, math.sin(angle), center[1], sides[1])]:
        slope = slope or 1e-12  # a ray parallel to this side
        first, second = sorted([(middle - side / 2 - start) / slope,
                                (middle + side / 2 - start) / slope])
        enter, leave = max(enter, first), min(leave, second)
    return enter if enter < leave else math.inf


def true_range(x, y, angle):
    """Return the distance from a point to the nearest obstacle of the world in one direction."""
    n, ray = NUMBERS, (x, y, angle)
    return min(
        _rectangle(ray, (n['box_x'], 0.0), (n['box_side'], n['box_side'])),
        _rectangle(ray, (n['wall_x'], n['wall_y']), (n['wall_length'], n['wall_thickness'])),
        _circle(ray, (n['cylinder_x'], n['cylinder_y']), n['cylinder_radius']))
