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

"""
Drive the route of lesson 06 and compare every odometry with the simulated truth.

The tests share one simulation and run in order. Poses are compared at the same simulation
time, so a slow machine changes nothing.
"""

from collections import namedtuple
import math
import os
import re
import signal
import subprocess

from files import note_numbers
from nav_msgs.msg import Odometry
from pai_bringup.route import LENGTH, WIDTH
import pytest
from simulation import CONTROLLERS, Simulation

DOMAIN_ID = 72  # its own, so that these tests cannot hear other ROS 2 nodes on the machine
N = note_numbers('Chosen numbers for the odometry')
LIMIT_S = N['drive_limit']  # of real time, for one drive on a busy machine
CONTROLLER = '/diff_drive_controller/odom'
Result = namedtuple('Result', 'x y heading off turned')


@pytest.fixture(scope='module')
def sim(tmp_path_factory):
    folder = tmp_path_factory.mktemp('odometry')
    simulation = Simulation(DOMAIN_ID, folder / 'output.txt')
    simulation.messages = []
    simulation.node.create_subscription(
        Odometry, CONTROLLER, simulation.messages.append, 10)
    programs = []
    try:
        simulation.wait_until_ready()
        simulation.run_for(1.0)  # the robot settles on its wheels
        for name, factor in [('uncorrected', 1.0), ('corrected', N['separation_factor'])]:
            programs.append(_start(
                folder / name, 'wheel_odometry', '-r', f'__node:={name}',
                '-p', f'separation_factor:={factor}'))
        yield simulation
        # Only up to here: when Ctrl+C arrives at a bad moment, rclpy can end with an error.
        assert [program.poll() for program in programs] == [None, None]
        log = simulation.log()
    finally:
        for program in programs:
            _kill(program)
        left = simulation.stop()
    assert left == [], f'still running after the launch file stopped: {left}'
    for word in ['Traceback', '[ERROR]', 'process has died']:
        assert word not in log, log


def _start(log, name, *arguments):
    # GZ_PARTITION is already set: Simulation needs it for its own Gazebo node.
    with log.open('w') as output:
        return subprocess.Popen(
            ['ros2', 'run', 'pai_bringup', name, '--ros-args', *arguments],
            env=dict(os.environ, ROS_DOMAIN_ID=str(DOMAIN_ID)),
            stdout=output, stderr=subprocess.STDOUT, start_new_session=True)


def _kill(program):
    if program.poll() is None:
        os.killpg(program.pid, signal.SIGKILL)
    program.wait()


def _numbers(report, name):
    """Return the numbers with a decimal point in the line of the report with this name."""
    line = next(line for line in report.splitlines() if line.startswith(name + ' '))
    return [float(number) for number in re.findall(r'-?\d+\.\d+', line)]


def _pause(sim, program):
    """Freeze the driver in the middle of the drive, longer than compare_odometry waits."""
    sim.wait(lambda: sim.truth[-1].x < -LENGTH / 2, 'the middle of the drive', LIMIT_S)
    os.killpg(program.pid, signal.SIGSTOP)
    try:
        sim.run_for(4.0)
        # The robot stood still for a while. That is not the end of the drive.
        assert sim.truth[-1].x == pytest.approx(sim.truth[-60].x, abs=0.001)
    finally:
        os.killpg(program.pid, signal.SIGCONT)


def _drive(sim, folder, *arguments, pause=False):
    """Drive the route once; return {topic: result} from the report of compare_odometry."""
    topics = ['/uncorrected/odom', '/corrected/odom', CONTROLLER]
    report = folder / 'report'
    programs = [_start(report, 'compare_odometry', '-p', f'topics:={topics}'.replace("'", '"'))]
    try:
        sim.wait(lambda: 'watching' in report.read_text(), 'compare_odometry is ready')
        programs.append(_start(folder / 'drive', 'drive_route', *arguments))
        if pause:
            _pause(sim, programs[1])
            assert programs[0].poll() is None, report.read_text()
        sim.wait(lambda: programs[1].poll() is not None, 'the end of the drive', LIMIT_S)
        assert programs[1].returncode == 0, (folder / 'drive').read_text()
        sim.wait(lambda: programs[0].poll() is not None, 'the report')
        assert programs[0].returncode == 0, report.read_text()
    finally:
        for program in programs:
            _kill(program)
    text = report.read_text()
    print(text)
    # A report about a part of the drive would be worth nothing.
    x, y, heading = _numbers(text, 'truth')
    assert math.hypot(x, y) <= N['home_position']
    assert abs(heading) <= N['home_heading']
    found = {}
    for topic in topics:
        found[topic] = Result(*_numbers(text, topic)[:5])
    found['apart'] = float(re.search(
        rf'^/corrected/odom and {CONTROLLER}: at most (\d+\.\d+) m', text, re.MULTILINE)[1])
    return found


@pytest.fixture(scope='module')
def drive(sim, tmp_path_factory):
    return _drive(sim, tmp_path_factory.mktemp('drive'))


def test_without_the_correction_the_position_is_far_off(drive):
    assert drive['/uncorrected/odom'].off > N['uncorrected_position']


def test_the_corrected_controller_stays_within_its_limits(drive):
    assert drive[CONTROLLER].off <= N['corrected_position']
    assert drive[CONTROLLER].turned <= N['corrected_heading']


def test_the_own_node_agrees_with_the_controller(drive):
    own, controller = drive['/corrected/odom'], drive[CONTROLLER]
    assert math.dist(own[:2], controller[:2]) <= N['same_position']
    # The route is closed: a node that mirrors the way would end in the right place too.
    assert drive['apart'] <= N['same_position']
    assert own.heading == pytest.approx(controller.heading, abs=0.5)


def test_the_robot_really_drove_around_the_rectangle(sim, drive):
    assert min(pose.x for pose in sim.truth) == pytest.approx(-LENGTH, abs=0.3)
    assert max(pose.y for pose in sim.truth) == pytest.approx(WIDTH, abs=0.3)


def test_the_odometry_says_how_good_it_is(sim):
    xy, yaw, other = N['pose_variance_xy'], N['pose_variance_yaw'], N['other_variance']
    msg = sim.messages[-1]
    for values, expected in [
            (msg.pose.covariance, [xy, xy, other, other, other, yaw]),
            (msg.twist.covariance, [N['twist_variance_x'], other, other, other, other,
                                    N['twist_variance_yaw']])]:
        assert list(values[::7]) == pytest.approx(expected)
        assert sum(value != 0.0 for value in values) == 6


def test_exercise_2_turns_on_the_spot_need_a_smaller_factor(sim, tmp_path):
    program = _start(tmp_path / 'spot', 'spot_factor')
    try:
        sim.wait(lambda: program.poll() is not None, 'two turns on the spot')
    finally:
        _kill(program)
    text = (tmp_path / 'spot').read_text()
    assert program.returncode == 0, text
    factors = [float(value) for value in re.findall(r'factor (\d\.\d+)', text)]
    assert len(factors) == 2
    for value in factors:
        assert 0.87 < value < N['separation_factor'] - 0.005, text


def test_exercise_1_the_other_direction_errs_to_the_other_side(sim, drive, tmp_path):
    other = _drive(sim, tmp_path, '-p', 'other_direction:=true', pause=True)
    first, second = drive['/uncorrected/odom'], other['/uncorrected/odom']
    # With left turns the wheels place the robot to the right, and the other way round.
    assert first.y < -0.2
    assert second.y > 0.2
    assert first.heading < 0 < second.heading
    assert second.off > N['uncorrected_position']
    assert other[CONTROLLER].off <= N['corrected_position']
    assert other[CONTROLLER].turned <= N['corrected_heading']


def test_everything_still_runs(sim):
    assert sim.active_controllers() == CONTROLLERS
