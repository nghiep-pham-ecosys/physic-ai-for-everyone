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

"""How long to drive for a given distance. Plain Python, so it needs no simulator."""

import math


def plan_drive(distance, top_speed, acceleration):
    """
    Return the speed to command and the time to command it, for a straight drive.

    The robot speeds up and brakes at the same rate. What it loses while it speeds up,
    it gains while it brakes, so it covers speed times time. A negative distance is a
    drive in reverse.
    """
    if not math.isfinite(distance) or distance == 0.0:
        raise ValueError(f'distance must be a number other than 0, not {distance}')
    if top_speed <= 0.0 or acceleration <= 0.0:
        raise ValueError('top_speed and acceleration must be above 0')
    # A short drive has no room to reach top_speed: half of it goes into speeding up.
    speed = min(top_speed, math.sqrt(abs(distance) * acceleration))
    return math.copysign(speed, distance), abs(distance) / speed
