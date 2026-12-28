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

"""Exercise 1 of lesson 05: find how far the way ahead is free."""

import math

from pai_bringup.scan import is_distance


def free_ahead(ranges, angle_min, angle_increment, range_min, range_max, half_angle):
    """
    Return the free distance in a sector around straight ahead, or None if it is unknown.

    Each kind of invalid range means something else here. inf: free as far as the lidar can
    see. -inf: something is closer than it can measure, so nothing is free. nan and numbers
    outside the limits: no information. Without any information there is no answer.
    """
    seen = []
    for index, value in enumerate(ranges):
        # remainder gives the same angle between -180 and 180 degrees.
        angle = math.remainder(angle_min + index * angle_increment, math.tau)
        if abs(angle) > half_angle:
            continue
        if value == math.inf:
            seen.append(range_max)
        elif value == -math.inf:
            seen.append(0.0)
        elif is_distance(value, range_min, range_max):
            seen.append(value)
    return min(seen, default=None)
