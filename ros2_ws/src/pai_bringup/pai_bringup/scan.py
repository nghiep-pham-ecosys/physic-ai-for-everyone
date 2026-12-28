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

"""Find the nearest obstacle in a laser scan. Plain Python, so it needs no simulator."""

import math


def is_distance(value, range_min, range_max):
    """
    Return True if one value of a scan is a measured distance.

    A scan also holds values that are not: inf (nothing in range), -inf (too close) and
    nan (failed). A comparison with nan is always False, so this one line rejects all three.
    """
    return range_min <= value <= range_max


def nearest(ranges, angle_min, angle_increment, range_min, range_max):
    """
    Return (distance, angle) of the nearest obstacle, or None if the scan shows none.

    The angle is in radians, counterclockwise from straight ahead: left is positive.
    """
    distances = [
        (value, index) for index, value in enumerate(ranges)
        if is_distance(value, range_min, range_max)]
    if not distances:
        return None
    distance, index = min(distances)
    return distance, angle_min + index * angle_increment


def to_point(distance, angle):
    """Return (x, y) of a measurement, in the frame of the lidar: x ahead, y left."""
    return distance * math.cos(angle), distance * math.sin(angle)
