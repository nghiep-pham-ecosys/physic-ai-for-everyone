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
Compare the sensors of pai_bot with the simulated truth. The tests share one simulation.

The truth is the pose of the robot from Gazebo and the obstacles of the design note. The
tolerances come from the noise in the design note, and time is simulation time.
"""

from contextlib import contextmanager
import math
import os
import signal
import statistics
import subprocess

from files import note_numbers
from geometry_msgs.msg import PointStamped
from pai_bringup.free_ahead import free_ahead
import pytest
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import Imu, LaserScan
from simulation import CONTROLLERS, Simulation
from tf2_ros import Buffer, TransformListener
from world_rays import true_range

DOMAIN_ID = 71  # its own, so that these tests cannot hear other ROS 2 nodes on the machine
N = note_numbers('Chosen numbers for the sensors')
DERIVED = note_numbers('Derived numbers for the sensors')
ROBOT = note_numbers('Approved numbers')
DRIVE = note_numbers('Chosen numbers for the simulation')
# A deviation of five standard deviations happens about once in two million values.
SIGMAS = 5
# Gazebo reads the ranges from an image, so they are not exact even without noise.
RENDER_ERROR = 0.01  # m, on surfaces that the ray does not graze
GRAVITY = 9.8  # m/s^2, the default of Gazebo
# The measurements hit the jerks of the drive one by one. Added up over one change of speed,
# this gives a random error with this standard deviation. Measured; see the design note.
JERK_ERROR = 0.044  # m/s


def _time(msg):
    return msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9


@pytest.fixture(scope='module')
def sim(tmp_path_factory):
    simulation = Simulation(
        DOMAIN_ID, tmp_path_factory.mktemp('sensors') / 'output.txt',
        launch_file='sensors.launch.py')
    simulation.scans, simulation.imu = [], []
    simulation.node.create_subscription(
        LaserScan, '/scan', simulation.scans.append, qos_profile_sensor_data)
    simulation.node.create_subscription(
        Imu, '/imu/data_raw', simulation.imu.append, qos_profile_sensor_data)
    simulation.tf = Buffer()
    listener = TransformListener(simulation.tf, simulation.node)
    try:
        simulation.wait_until_ready()
        simulation.wait(lambda: simulation.scans, 'a scan on /scan')
        simulation.wait(lambda: simulation.imu, 'an IMU message on /imu/data_raw')
        simulation.run_for(1.0)  # the robot settles on its wheels
        yield simulation
        log = simulation.log()  # up to here nothing was asked to stop
    finally:
        listener.unregister()
        left = simulation.stop()
    assert left == [], f'still running after the launch file stopped: {left}'
    for word in ['Traceback', '[ERROR]', 'process has died']:
        assert word not in log, log


def _new_scans(sim, count):
    """Return the next scans; the robot must stand still."""
    since = sim.now
    sim.wait(lambda: sum(_time(scan) > since for scan in sim.scans) >= count, f'{count} scans')
    return [scan for scan in sim.scans if _time(scan) > since][:count]


def _imu_between(sim, start, end):
    sim.wait(lambda: _time(sim.imu[-1]) >= end, 'IMU messages')
    return [msg for msg in sim.imu if start <= _time(msg) < end]


def _integral(messages, value):
    """Add up value times time."""
    return sum(value(b) * (_time(b) - _time(a)) for a, b in zip(messages, messages[1:]))


def test_the_messages_name_frames_of_the_robot(sim):
    assert sim.scans[-1].header.frame_id == 'lidar_link'
    assert sim.imu[-1].header.frame_id == 'sensor'
    top = note_numbers('Derived numbers')['body_top_height'] - ROBOT['wheel_radius']
    for frame, height in [('lidar_link', top + N['lidar_z']), ('sensor', top)]:
        sim.wait(lambda: sim.tf.can_transform('base_link', frame, Time()), f'frame {frame}')
        found = sim.tf.lookup_transform('base_link', frame, Time()).transform
        place = found.translation
        assert (place.x, place.y, place.z) == pytest.approx((ROBOT['mount_x'], 0.0, height))
        assert found.rotation.w == pytest.approx(1.0)


def test_the_scan_has_the_shape_of_the_note(sim):
    scan = sim.scans[-1]
    step = math.tau / N['lidar_samples']
    assert len(scan.ranges) == N['lidar_samples']
    assert scan.angle_min == pytest.approx(-math.pi, abs=1e-5)
    assert scan.angle_increment == pytest.approx(step, abs=1e-6)
    assert scan.angle_max == pytest.approx(math.pi - step, abs=1e-5)
    assert (scan.range_min, scan.range_max) == pytest.approx(
        (N['lidar_min_range'], N['lidar_max_range']))


def test_the_time_stamps_follow_simulation_time(sim):
    sim.run_for(1.0)
    for messages, period in [(sim.scans, 1 / N['lidar_rate']), (sim.imu, N['imu_period'])]:
        assert abs(_time(messages[-1]) - sim.now) < 0.5
        steps = [_time(b) - _time(a) for a, b in zip(messages, messages[1:])]
        # A message can be lost or come one physics step later. The usual step is exact.
        assert statistics.median(steps) == pytest.approx(period, abs=1e-6)


def _check_every_ray(sim, count=20):
    """Compare the mean of some scans with the obstacles of the design note, ray by ray."""
    scans = _new_scans(sim, count)
    pose = sim.truth[-1]
    x = pose.x + ROBOT['mount_x'] * math.cos(pose.yaw)
    y = pose.y + ROBOT['mount_x'] * math.sin(pose.yaw)
    half_step = scans[0].angle_increment / 2
    compared = 0
    for index in range(len(scans[0].ranges)):
        angle = pose.yaw + scans[0].angle_min + index * scans[0].angle_increment
        around = [true_range(x, y, angle + turn) for turn in (-half_step, 0.0, half_step)]
        values = [scan.ranges[index] for scan in scans]
        if all(math.isinf(value) for value in around):
            assert values == [math.inf] * count, f'ray {index} should see nothing'
            compared += 1
        elif all(math.isfinite(value) for value in around):
            # On a surface that the ray grazes, half a step more or less makes a difference.
            allowed = (max(around) - min(around)) / 2 + RENDER_ERROR
            allowed += SIGMAS * N['lidar_noise'] / math.sqrt(count)
            assert statistics.mean(values) == pytest.approx(around[1], abs=allowed), index
            compared += 1
        # Else the ray passes the edge of an obstacle, and both answers are right.
    assert compared > 0.95 * len(scans[0].ranges)


def test_every_ray_matches_the_world(sim):
    _check_every_ray(sim)


def test_the_distance_to_the_box_and_to_the_wall(sim):
    scans = _new_scans(sim, 20)
    allowed = SIGMAS * N['lidar_noise'] / math.sqrt(len(scans)) + RENDER_ERROR
    for angle, distance in [(0, DERIVED['box_distance']), (-90, DERIVED['wall_distance'])]:
        values = [scan.ranges[180 + angle] for scan in scans]
        assert statistics.mean(values) == pytest.approx(distance, abs=allowed)


def test_the_ranges_have_the_noise_of_the_note(sim):
    scans = _new_scans(sim, 20)
    variances = [statistics.variance(values) for values in zip(*(s.ranges for s in scans))
                 if all(math.isfinite(value) for value in values)]
    assert len(variances) > 100
    allowed = SIGMAS / math.sqrt(2 * len(variances) * (len(scans) - 1))
    assert math.sqrt(statistics.mean(variances)) == pytest.approx(
        N['lidar_noise'], rel=allowed)


def test_the_imu_at_rest(sim):
    start = sim.now
    messages = _imu_between(sim, start, start + 2.0)
    root = math.sqrt(len(messages))
    for quantity, stddev, truth in [
            ('angular_velocity', N['gyro_noise'], {'x': 0.0, 'y': 0.0, 'z': 0.0}),
            # The floor pushes the robot up, and that is what an accelerometer feels.
            ('linear_acceleration', N['accel_noise'], {'x': 0.0, 'y': 0.0, 'z': GRAVITY})]:
        for axis, expected in truth.items():
            values = [getattr(getattr(msg, quantity), axis) for msg in messages]
            assert statistics.mean(values) == pytest.approx(
                expected, abs=SIGMAS * stddev / root), (quantity, axis)
            assert statistics.stdev(values) == pytest.approx(
                stddev, rel=SIGMAS / math.sqrt(2) / root), (quantity, axis)
    # The message says how noisy it is, and it has no orientation.
    msg = messages[-1]
    assert msg.angular_velocity_covariance[0] == pytest.approx(N['gyro_noise']**2)
    assert msg.linear_acceleration_covariance[0] == pytest.approx(N['accel_noise']**2)
    q = msg.orientation
    assert (q.x, q.y, q.z, q.w) == (0.0, 0.0, 0.0, 0.0)


@contextmanager
def _node(sim, name, topic):
    """Run one node of this package and collect the points that it publishes."""
    points = []
    subscription = sim.node.create_subscription(PointStamped, topic, points.append, 10)
    program = subprocess.Popen(
        ['ros2', 'run', 'pai_bringup', name], env=dict(os.environ, ROS_DOMAIN_ID=str(DOMAIN_ID)),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        yield points
        # Only up to here: when Ctrl+C arrives at a bad moment, rclpy itself can end with an error.
        assert program.poll() is None, program.communicate()[0]
    finally:
        if program.poll() is None:
            os.killpg(program.pid, signal.SIGKILL)
        program.communicate()
        sim.node.destroy_subscription(subscription)


def test_the_nearest_obstacle_is_the_wall_and_exercise_2(sim):
    noise = SIGMAS * N['lidar_noise'] + RENDER_ERROR
    wall = DERIVED['wall_distance']
    with _node(sim, 'nearest_obstacle', '/nearest_obstacle') as seen, \
            _node(sim, 'obstacle_in_base', '/obstacle_in_base') as in_base:
        sim.wait(lambda: len(seen) >= 10 and len(in_base) >= 10, 'points from both nodes')

    # Far along the wall the noise cannot make a range shorter than the wall is away.
    sideways = math.sqrt((wall + noise)**2 - wall**2)
    scans = {_time(scan) for scan in sim.scans}
    for point in seen:
        assert point.header.frame_id == 'lidar_link'
        assert _time(point) in scans
        assert point.point.y == pytest.approx(-wall, abs=noise)
        assert abs(point.point.x) < sideways

    # The lidar is ahead of base_link and above it. The point is the same one.
    seen_at = {_time(point): point.point for point in seen}
    pairs = [(seen_at[_time(p)], p) for p in in_base if _time(p) in seen_at]
    assert len(pairs) >= 5
    up = note_numbers('Derived numbers')['body_top_height'] - ROBOT['wheel_radius']
    for before, after in pairs:
        assert after.header.frame_id == 'base_link'
        assert after.point.x == pytest.approx(before.x + ROBOT['mount_x'])
        assert after.point.y == pytest.approx(before.y)
        assert after.point.z == pytest.approx(up + N['lidar_z'])


def test_exercise_1_the_free_way_ahead(sim):
    scan = _new_scans(sim, 1)[0]
    found = free_ahead(
        scan.ranges, scan.angle_min, scan.angle_increment, scan.range_min, scan.range_max,
        math.radians(5))
    assert found == pytest.approx(
        DERIVED['box_distance'], abs=SIGMAS * N['lidar_noise'] + RENDER_ERROR)


def test_the_accelerometer_feels_the_drive(sim):
    """Acceleration times time is speed: up to full speed and down to zero, forth and back."""
    speed = DRIVE['max_speed']
    gains = []
    # The sign says whether the speed along x goes up or down.
    for command, sign in [(speed, 1), (0.0, -1), (-speed, -1), (0.0, 1)]:
        start = sim.now
        sim.command = (command, 0.0)
        sim.run_for(1.0)
        messages = _imu_between(sim, start, sim.now)
        gains.append(sign * _integral(messages, lambda msg: msg.linear_acceleration.x))
    sim.command = None
    assert statistics.mean(gains) == pytest.approx(
        speed, abs=SIGMAS * JERK_ERROR / math.sqrt(len(gains)))


def test_the_gyroscope_knows_the_turn_better_than_the_wheels(sim):
    start, before, believed = sim.now, sim.truth[-1], sim.odometry[-1]
    poses = sim.drive(0.0, 1.0, 1.5)
    messages = _imu_between(sim, start, sim.now)
    turned = poses[-1].yaw - before.yaw
    measured = _integral(messages, lambda msg: msg.angular_velocity.z)
    allowed = SIGMAS * N['gyro_noise'] * N['imu_period'] * math.sqrt(len(messages)) + 0.02
    assert turned > 1.0
    assert measured == pytest.approx(turned, abs=allowed)
    assert abs(measured - turned) < abs(sim.odometry[-1].yaw - believed.yaw - turned)


def test_every_ray_still_matches_after_the_drive(sim):
    _check_every_ray(sim)


def test_everything_still_runs(sim):
    assert sim.active_controllers() == CONTROLLERS
