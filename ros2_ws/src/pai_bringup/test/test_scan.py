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

"""Check the scan logic of lesson 05 with synthetic scans. No simulator is needed."""

import math

from pai_bringup.free_ahead import free_ahead
from pai_bringup.scan import nearest, to_point
import pytest

INF, NAN = math.inf, math.nan
STEP = math.radians(90)
# Four rays: behind, right, ahead, left. The lidar measures from 0.1 m to 8 m.
SCAN = {'angle_min': -math.pi, 'angle_increment': STEP, 'range_min': 0.1, 'range_max': 8.0}


@pytest.mark.parametrize('ranges, expected', [
    ([4.0, 3.0, 2.0, 5.0], (2.0, 0.0)),
    ([4.0, 3.0, 5.0, 2.0], (2.0, STEP)),              # left is positive
    ([4.0, 2.0, 5.0, 3.0], (2.0, -STEP)),
    ([INF, INF, 5.0, INF], (5.0, 0.0)),               # inf: nothing in range
    ([NAN, 3.0, NAN, 4.0], (3.0, -STEP)),             # nan: the measurement failed
    ([-INF, 3.0, 4.0, 5.0], (3.0, -STEP)),            # -inf: too close
    ([0.0, 0.05, 4.0, -1.0], (4.0, 0.0)),             # below range_min
    ([9.0, 8.5, 7.0, 100.0], (7.0, 0.0)),             # above range_max
    ([0.1, 8.0, 8.0, 8.0], (0.1, -math.pi)),          # the limits themselves are valid
])
def test_the_nearest_obstacle(ranges, expected):
    assert nearest(ranges, **SCAN) == pytest.approx(expected)


@pytest.mark.parametrize('ranges', [
    [], [INF] * 4, [-INF] * 4, [NAN] * 4, [NAN, INF, -INF, 0.0]])
def test_a_scan_without_a_distance_has_no_nearest_obstacle(ranges):
    assert nearest(ranges, **SCAN) is None


def test_a_point_is_x_ahead_and_y_left():
    assert to_point(2.0, 0.0) == pytest.approx((2.0, 0.0))
    assert to_point(2.0, STEP) == pytest.approx((0.0, 2.0))
    assert to_point(2.0, -STEP) == pytest.approx((0.0, -2.0))


@pytest.mark.parametrize('ahead, expected', [
    ([3.0, 2.0, 4.0], 2.0),
    ([3.0, INF, 4.0], 3.0),
    ([INF, INF, INF], 8.0),     # free as far as the lidar can see
    ([3.0, -INF, 4.0], 0.0),    # too close to measure is not free
    ([3.0, NAN, 4.0], 3.0),
    ([NAN, NAN, INF], 8.0),
    ([NAN, NAN, NAN], None),    # no information is not free either
    ([0.05, 9.0, NAN], None),
])
def test_exercise_1_the_free_way_ahead(ahead, expected):
    # One ray per degree from -180 degrees; index 180 is straight ahead.
    ranges = [1.0] * 360
    ranges[179:182] = ahead
    scan = dict(SCAN, angle_increment=math.radians(1), half_angle=math.radians(1.5))
    assert free_ahead(ranges, **scan) == expected
    # The same scan from a lidar that counts from 0 to 359 degrees.
    turned = ranges[180:] + ranges[:180]
    assert free_ahead(turned, **dict(scan, angle_min=0.0)) == expected


def test_exercise_1_an_empty_scan_says_nothing():
    assert free_ahead([], **SCAN, half_angle=0.1) is None
