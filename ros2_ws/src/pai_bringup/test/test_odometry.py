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

"""Check the math of lesson 06 with made-up wheels and drives. No simulator is needed."""

import math
from pathlib import Path

from files import note_numbers
from pai_bringup import compare_odometry, route, spot_factor
from pai_bringup.compare_odometry import compare, GAP_S, gaps, pose_at
from pai_bringup.odometry import advance, between, difference, Pose, seen_from
from pai_bringup.spot_factor import factor
import pytest
from world_rays import true_range

HOME = Pose(0.0, 0.0, 0.0)
SEPARATION = 0.28
N = note_numbers('Chosen numbers for the odometry')


def _roll(left, right, separation=SEPARATION, steps=100, start=HOME):
    pose = start
    for _ in range(steps):
        pose = advance(pose, left / steps, right / steps, separation)
    return pose


def test_equal_ways_go_straight():
    assert _roll(1.0, 1.0) == pytest.approx((1.0, 0.0, 0.0))
    assert _roll(1.0, 1.0, start=Pose(1.0, 2.0, math.pi / 2)) == pytest.approx(
        (1.0, 3.0, math.pi / 2))


def test_opposite_ways_turn_on_the_spot():
    way = math.pi / 2 * SEPARATION / 2
    assert _roll(-way, way) == pytest.approx((0.0, 0.0, math.pi / 2), abs=1e-12)


def test_a_quarter_circle_ends_where_geometry_says():
    # The left wheel rolls on the inner circle.
    inner, outer = 1.0 - SEPARATION / 2, 1.0 + SEPARATION / 2
    end = _roll(inner * math.pi / 2, outer * math.pi / 2)
    assert end == pytest.approx((1.0, 1.0, math.pi / 2), abs=1e-4)


def test_a_smaller_separation_means_a_larger_turn():
    way = 0.1
    full, corrected = _roll(-way, way), _roll(-way, way, SEPARATION * 0.92)
    assert full.yaw / corrected.yaw == pytest.approx(0.92)


def test_a_pose_seen_from_the_start():
    start = Pose(1.0, 1.0, math.pi / 2)
    assert seen_from(start, start) == pytest.approx((0.0, 0.0, 0.0))
    # One meter ahead of the start, now facing the other way.
    assert seen_from(start, Pose(1.0, 2.0, -math.pi / 2)) == pytest.approx(
        (1.0, 0.0, -math.pi), abs=1e-12)


def test_the_difference_takes_the_short_way_around():
    away, turned = difference(Pose(0.0, 0.0, 3.1), Pose(3.0, 4.0, -3.1))
    assert (away, turned) == pytest.approx((5.0, math.tau - 6.2))
    assert between(Pose(0.0, 0.0, 3.1), Pose(1.0, 0.0, -3.1), 0.5) == pytest.approx(
        (0.5, 0.0, math.pi))


def test_the_comparison_uses_the_same_moment_and_the_same_start():
    # The robot stands somewhere in the world, and drives 1 m/s to its left side.
    truth = [(t / 10, Pose(5.0, t / 10, math.pi / 2)) for t in range(51)]
    # The odometry starts later, at zero, and says 10 % too little.
    believed = [(t / 10 + 0.05, Pose(0.09 * (t - 10), 0.0, 0.0)) for t in range(10, 49)]
    pose, (away, turned), (most, _) = compare(truth, believed)
    assert pose == pytest.approx((0.09 * 37, 0.0, 0.0))
    assert (away, turned) == pytest.approx((0.01 * 37, 0.0), abs=1e-9)
    assert most == pytest.approx(away)


def test_a_mirrored_way_is_far_off_although_it_ends_at_the_same_place():
    way = [(0.0, 0.0), (0.0, 0.0), (1.0, 1.0), (2.0, 0.0), (0.0, 0.0), (0.0, 0.0)]
    truth = [(float(t), Pose(x, y, 0.0)) for t, (x, y) in enumerate(way)]
    mirrored = [(time, Pose(pose.x, -pose.y, 0.0)) for time, pose in truth]
    _, (away, _), (most, _) = compare([(-1.0, HOME), *truth], mirrored)
    assert (away, most) == pytest.approx((0.0, 2.0))


def test_a_gap_in_the_truth_is_reported_and_left_out():
    # The robot drives a detour while nobody sees it. A straight line would be wrong there.
    truth = [(0.0, HOME), (0.1, HOME), (0.2, HOME), (5.2, HOME), (5.3, HOME)]
    believed = [(0.05, HOME), (0.15, HOME), (2.0, Pose(3.0, 0.0, 0.0)), (5.25, HOME)]
    assert gaps(truth) == [(0.2, 5.2)]
    _, end, most = compare(truth, believed)
    assert end == most == (0.0, 0.0)


def test_a_track_that_ends_early_is_an_error():
    truth = [(t / 10, Pose(t / 10, 0.0, 0.0)) for t in range(51)]
    compare(truth, truth[:-1])  # the last message may be on its way
    with pytest.raises(ValueError, match='ends 2.0 s before the end of the truth'):
        compare(truth, truth[:-20])


def test_a_comparison_without_common_time_is_an_error():
    track = [(0.0, HOME), (1.0, HOME)]
    with pytest.raises(ValueError, match='no time in common'):
        compare(track, [(2.0, HOME)])
    with pytest.raises(ValueError, match='does not cover'):
        pose_at(track, 1.5)


def _drive(corners):
    """Follow a route with a perfect robot; return its poses and the turn it added up."""
    poses, turned, step = [HOME], 0.0, 0.02
    driver = route.follow(corners)
    next(driver)
    while True:
        assert len(poses) < 10000, 'the route does not end'
        try:
            speed, rate = driver.send(poses[-1])
        except StopIteration:
            return poses, turned
        way = rate * step * SEPARATION / 2
        poses.append(advance(poses[-1], speed * step - way, speed * step + way, SEPARATION))
        turned += rate * step


@pytest.mark.parametrize('corners, side', [
    (route.ROUTE, 1), (route.OTHER_DIRECTION, -1)])
def test_the_route_comes_home_and_its_turns_do_not_cancel(corners, side):
    poses, turned = _drive(corners)
    away, angle = difference(poses[-1], HOME)
    assert away < route.REACHED + 0.01
    assert angle < route.FACING + 1e-9
    assert turned == pytest.approx(side * math.tau, abs=0.02)
    for x, y in corners:
        assert min(math.dist((x, y), pose[:2]) for pose in poses) < route.REACHED


@pytest.mark.parametrize('corners', [route.ROUTE, route.OTHER_DIRECTION])
def test_the_route_stays_clear_of_the_obstacles(corners):
    # The furthest point of the robot from its axle is a rear corner, 0.28 m away.
    for pose in _drive(corners)[0][::10]:
        assert min(true_range(pose.x, pose.y, math.radians(a)) for a in range(360)) > 0.4


def test_the_route_is_the_one_of_the_note():
    assert (route.LENGTH, route.WIDTH, route.SHIFT) == (
        N['route_length'], N['route_width'], N['route_shift'])
    assert (route.SPEED, route.TURN_RATE, route.GAIN, route.REACHED, route.FACING) == (
        N['route_speed'], N['route_turn_rate'], N['route_gain'], N['route_reached'],
        N['route_facing'])
    assert route.STALE == N['route_stale'] == GAP_S


def test_the_other_numbers_of_the_programs_are_those_of_the_note():
    assert (compare_odometry.MOVED, compare_odometry.STILL_S, compare_odometry.LATE_S) == (
        N['compare_moved'], N['compare_still'], N['compare_late'])
    assert (spot_factor.TURN_RATE, spot_factor.SETTLE_S) == (
        N['spot_turn_rate'], N['spot_settle'])


def test_run_sh_uses_the_numbers_of_the_note():
    script = next(p for p in Path(__file__).resolve().parents if (p / 'lessons').is_dir())
    text = (script / 'lessons/06-odometry/run.sh').read_text()
    for name in ['separation_factor', 'corrected_position', 'corrected_heading',
                 'uncorrected_position', 'same_position', 'home_position', 'home_heading',
                 'drive_limit']:
        found = [float(line.split('=')[1].split()[0]) for line in text.splitlines()
                 if line.startswith(f'{name}=')]
        assert found == [N[name]], name


def test_exercise_2_the_factor():
    # Wheels that report 9 of 10 radians.
    assert factor(9.0 * SEPARATION, SEPARATION, 10.0) == pytest.approx(0.9)
    assert factor(-9.0 * SEPARATION, SEPARATION, -10.0) == pytest.approx(0.9)
    with pytest.raises(ValueError, match='too small'):
        factor(0.1, SEPARATION, 0.5)
