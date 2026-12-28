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
Drive pai_bot in Gazebo without a GUI. The tests share one simulation and run in order.

On a busy machine the test may stop its commands late, and the robot then goes further. So
the tests compare what Gazebo, the wheels and the limits say, not the length of a drive.
"""

import math
import os
import subprocess

from files import BLOCK, note_numbers
import pytest
from rcl_interfaces.srv import GetParameters
from simulation import CONTROLLERS, Simulation

# Own domains so that these tests cannot hear other ROS 2 nodes on the machine.
DOMAIN_ID = 68
BROKEN_DOMAIN_ID = 69
NUMBERS = note_numbers('Chosen numbers for the simulation')
ROBOT = note_numbers('Approved numbers')
# From base_link to the front of the body.
FRONT = ROBOT['body_length'] / 2 + note_numbers('Chosen numbers')['body_x']


@pytest.fixture(scope='module')
def sim(tmp_path_factory):
    simulation = Simulation(DOMAIN_ID, tmp_path_factory.mktemp('sim') / 'output.txt')
    try:
        simulation.wait_until_ready()
        yield simulation
        log = simulation.log()  # up to here nothing was asked to stop
    finally:
        left = simulation.stop()
    assert left == [], f'still running after the launch file stopped: {left}'
    for word in ['Traceback', '[ERROR]', 'process has died']:
        assert word not in log, log


def _speeds(poses):
    """Return (time, speed along x) between poses at least 0.05 s apart."""
    result, last = [], poses[0]
    for pose in poses[1:]:
        if pose.time - last.time >= 0.05:
            result.append((pose.time, (pose.x - last.x) / (pose.time - last.time)))
            last = pose
    return result


def test_the_robot_stands_still_on_the_ground(sim):
    pose = sim.truth[-1]
    assert (pose.x, pose.y) == pytest.approx((0.0, 0.0), abs=0.001)
    assert pose.z == pytest.approx(ROBOT['wheel_radius'], abs=0.001)
    assert (pose.roll, pose.pitch, pose.yaw) == pytest.approx((0.0, 0.0, 0.0), abs=0.001)


def test_only_the_simulator_publishes_joint_states(sim):
    publishers = sim.node.get_publishers_info_by_topic('/joint_states')
    assert [item.node_name for item in publishers] == ['joint_state_broadcaster']
    assert sorted(sim.joints[-1].name) == ['left_wheel_joint', 'right_wheel_joint']


def test_the_controller_got_the_wheel_size_of_the_description(sim):
    client = sim.node.create_client(GetParameters, '/diff_drive_controller/get_parameters')
    sim.wait(client.service_is_ready, 'the parameters of diff_drive_controller')
    names = ['wheel_radius', 'wheel_separation']
    future = client.call_async(GetParameters.Request(names=names))
    sim.wait(future.done, 'the wheel size')
    values = [value.double_value for value in future.result().values]
    assert values == pytest.approx([ROBOT[name] for name in names])


def test_it_drives_forward_within_its_limits_and_does_not_tip(sim):
    # Ask for four times the speed limit.
    poses = sim.drive(4 * NUMBERS['max_speed'], 0.0, 2.0)
    speeds = _speeds(poses)
    assert max(speed for _, speed in speeds) == pytest.approx(NUMBERS['max_speed'], rel=0.05)
    changes = [(b - a) / (t2 - t1) for (t1, a), (t2, b) in zip(speeds, speeds[1:])]
    # Full speed was reached and lost again at the chosen rate; 20 % is for the sampling.
    assert max(changes) == pytest.approx(NUMBERS['max_accel'], rel=0.2)
    assert min(changes) == pytest.approx(-NUMBERS['max_accel'], rel=0.2)

    start, end = poses[0], poses[-1]
    assert end.x - start.x > 0.8
    assert abs(end.y - start.y) < 0.01
    assert abs(speeds[-1][1]) < 0.001
    # The caster stays down: all wheels on the ground means no pitch.
    assert max(abs(pose.pitch) for pose in poses) < math.radians(0.1)
    assert max(abs(pose.z - ROBOT['wheel_radius']) for pose in poses) < 0.001
    # Straight ahead with good grip, the wheels know how far the robot went.
    assert sim.odometry[-1].x == pytest.approx(end.x, abs=0.01)


def test_a_positive_turn_goes_left(sim):
    start, believed = sim.truth[-1], sim.odometry[-1]
    poses = sim.drive(0.0, 1.0, 1.0)
    turned = poses[-1].yaw - start.yaw
    assert 0.8 < turned < math.pi
    # The simulated wheels touch the ground across their width, so the robot turns about a
    # tenth further than its wheels suggest. See the design note.
    assert turned == pytest.approx(sim.odometry[-1].yaw - believed.yaw, rel=0.2)
    assert max(abs(pose.pitch) for pose in poses) < math.radians(0.1)
    # Turn back, so that the next tests can drive along x again.
    sim.command = (0.0, -0.3)
    sim.wait(lambda: sim.truth[-1].yaw < 0.05, 'a turn back to the right')
    sim.command = (0.0, 0.0)
    sim.run_for(1.0)
    sim.command = None
    assert abs(sim.truth[-1].yaw) < 0.1


def test_the_wheels_keep_their_distance_from_the_body(sim):
    """
    Measure the gap, over everything the robot did so far.

    Gazebo does not check contact between two links that share a joint, so a wheel that
    cuts into the body would not show up as a contact.
    """
    gap = note_numbers('Derived numbers')['wheel_clearance']
    for name, side in [('left_wheel_link', 1), ('right_wheel_link', -1)]:
        assert len(sim.links[name]) > 100
        for pose in sim.links[name]:
            inner = side * pose.y - ROBOT['wheel_thickness'] / 2
            assert inner - ROBOT['body_width'] / 2 == pytest.approx(gap, abs=1e-4)


def test_it_stops_when_the_commands_stop(sim):
    start = sim.truth[-1]
    sim.command = (-NUMBERS['max_speed'], 0.0)
    sim.wait(lambda: sim.truth[-1].x < start.x - 0.3, 'a drive in reverse')
    sim.command = None
    last = sim.truth[-1]
    sim.run_for(1.5)
    way = last.x - sim.truth[-1].x
    limit = note_numbers('Derived numbers for the simulation')['timeout_distance']
    assert way < limit + 0.05  # one more command can be on its way
    still = sim.truth[-1]
    sim.run_for(0.5)
    assert sim.truth[-1].x == pytest.approx(still.x, abs=0.001)


def _run_beside(sim, *command):
    """Run a program next to the simulation and return what it printed."""
    program = subprocess.Popen(
        command, env=dict(os.environ, ROS_DOMAIN_ID=str(DOMAIN_ID)),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        sim.wait(lambda: program.poll() is not None, f'the end of {" ".join(command)}')
    finally:
        if program.poll() is None:
            os.killpg(program.pid, 9)
        output = program.communicate()[0]
    assert program.returncode == 0, output
    return output


def test_exercise_2_drives_the_given_distance(sim):
    start = sim.truth[-1]
    _run_beside(sim, 'ros2', 'run', 'pai_bringup', 'drive_distance',
                '--ros-args', '-p', 'distance:=0.6', '-p', 'speed:=0.2')
    assert sim.truth[-1].x - start.x == pytest.approx(0.6, abs=0.06)


def test_exercise_1_a_block_stops_the_robot_but_not_its_odometry(sim):
    front = sim.truth[-1].x + 0.5  # the near side of the block, well before the box
    _run_beside(sim, 'ros2', 'run', 'ros_gz_sim', 'create', '-file', str(BLOCK),
                '-name', 'block', '-x', str(front + 0.1), '-z', '0.1')
    sim.drive(0.3, 0.0, 4.0)  # 1.2 m, if nothing were in the way
    # The command stops, so the robot stands against the block.
    assert sim.truth[-1].x == pytest.approx(front - FRONT, abs=0.03)
    # The wheels kept turning, so the robot believes that it went much further.
    assert sim.odometry[-1].x - sim.truth[-1].x > 0.3


def test_everything_still_runs(sim):
    assert sim.active_controllers() == CONTROLLERS


def test_a_broken_world_stops_the_launch_file(tmp_path):
    world = tmp_path / 'broken.sdf'
    world.write_text('<sdf version="1.9"><world name="pai_world">')
    simulation = Simulation(BROKEN_DOMAIN_ID, tmp_path / 'output.txt', f'world:={world}')
    try:
        with pytest.raises(AssertionError, match='the launch file stopped before'):
            simulation.wait_until_ready()
    finally:
        left = simulation.stop()
    assert left == []
