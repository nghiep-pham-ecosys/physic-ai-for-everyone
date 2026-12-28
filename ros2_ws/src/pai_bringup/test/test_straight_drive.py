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

from files import note_numbers
from pai_bringup import drive_distance
from pai_bringup.straight_drive import plan_drive
import pytest


def _drive(speed, duration, acceleration, step=1e-4):
    """Follow a command like the controller does, and return the distance."""
    now = distance = 0.0
    for tick in range(int((duration + abs(speed) / acceleration + 0.1) / step)):
        target = speed if tick * step < duration else 0.0
        change = max(-acceleration * step, min(acceleration * step, target - now))
        distance += (now + change / 2) * step
        now += change
    assert now == pytest.approx(0.0, abs=1e-9)
    return distance


@pytest.mark.parametrize('distance', [1.0, 0.3, 0.02, -0.5])
def test_the_plan_covers_the_distance(distance):
    speed, duration = plan_drive(distance, 0.5, 1.0)
    assert abs(speed) <= 0.5
    assert _drive(speed, duration, 1.0) == pytest.approx(distance, abs=1e-3)


def test_a_long_drive_uses_the_top_speed():
    assert plan_drive(1.0, 0.5, 1.0) == (0.5, 2.0)


def test_a_short_drive_never_reaches_it():
    assert plan_drive(0.01, 0.5, 1.0) == pytest.approx((0.1, 0.1))


@pytest.mark.parametrize('numbers', [
    (0.0, 0.5, 1.0), (float('nan'), 0.5, 1.0), (float('inf'), 0.5, 1.0),
    (1.0, 0.0, 1.0), (1.0, 0.5, -1.0)])
def test_numbers_without_a_plan_are_errors(numbers):
    with pytest.raises(ValueError):
        plan_drive(*numbers)


def test_the_node_uses_the_limits_of_the_note():
    n = note_numbers('Chosen numbers for the simulation')
    assert drive_distance.MAX_SPEED == n['max_speed']
    assert drive_distance.MAX_ACCEL == n['max_accel']
