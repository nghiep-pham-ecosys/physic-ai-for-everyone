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

"""Check the description of the sensors against the design note, without a simulation."""

import math
import xml.etree.ElementTree as ET

from files import MODEL, note, note_numbers, run, SENSOR_MODEL, WORLD
import pytest
from world_rays import true_range

SENSORS = note_numbers('Chosen numbers for the sensors')
DRIVE = note_numbers('Chosen numbers for the simulation')
ROBOT = note_numbers('Approved numbers')


def _expand(path):
    result = run('xacro', str(path))
    assert (result.returncode, result.stderr) == (0, '')
    return ET.fromstring(result.stdout)


@pytest.fixture(scope='module')
def robot():
    return _expand(SENSOR_MODEL)


def _sensor(robot, link, name):
    return robot.find(f"gazebo[@reference='{link}']/sensor[@name='{name}']")


def test_only_the_sensors_are_new(robot):
    """The robot of lesson 04 is inside, unchanged, and nothing that was added has a mass."""
    before, after = ([ET.canonicalize(ET.tostring(item), strip_text=True) for item in source]
                     for source in (_expand(MODEL), robot))
    assert after[:len(before)] == before
    assert [(item.tag, item.get('name') or item.get('reference'))
            for item in robot[len(before):]] == [
        ('link', 'lidar_link'), ('joint', 'lidar_joint'),
        ('gazebo', 'lidar_link'), ('gazebo', 'sensor')]
    assert len(robot.find("link[@name='lidar_link']")) == 0


def test_the_lidar_has_the_numbers_of_the_note(robot):
    joint = robot.find("joint[@name='lidar_joint']")
    assert joint.find('parent').get('link') == 'sensor'
    assert [float(v) for v in joint.find('origin').get('xyz').split()] == [
        0.0, 0.0, SENSORS['lidar_z']]
    lidar = _sensor(robot, 'lidar_link', 'lidar')
    assert float(lidar.find('update_rate').text) == SENSORS['lidar_rate']
    assert float(lidar.find('lidar/range/min').text) == SENSORS['lidar_min_range']
    assert float(lidar.find('lidar/range/max').text) == SENSORS['lidar_max_range']
    noise = lidar.find('lidar/noise')
    assert noise.find('type').text == 'gaussian'
    assert float(noise.find('mean').text) == 0.0
    assert float(noise.find('stddev').text) == SENSORS['lidar_noise']
    sweep = lidar.find('lidar/scan/horizontal')
    assert int(sweep.find('samples').text) == SENSORS['lidar_samples']
    step = math.tau / SENSORS['lidar_samples']
    assert float(sweep.find('min_angle').text) == pytest.approx(-math.pi)
    assert float(sweep.find('max_angle').text) == pytest.approx(math.pi - step)


def test_the_imu_has_the_numbers_of_the_note(robot):
    sensor = _sensor(robot, 'sensor', 'imu')
    assert 1 / float(sensor.find('update_rate').text) == pytest.approx(SENSORS['imu_period'])
    assert sensor.find('imu/enable_orientation').text == 'false'
    for quantity, stddev in [('angular_velocity', SENSORS['gyro_noise']),
                             ('linear_acceleration', SENSORS['accel_noise'])]:
        axes = sensor.find(f'imu/{quantity}')
        assert [axis.tag for axis in axes] == ['x', 'y', 'z']
        for axis in axes:
            assert axis.find('noise').get('type') == 'gaussian'
            assert float(axis.find('noise/mean').text) == 0.0
            assert float(axis.find('noise/stddev').text) == stddev


def test_the_imu_does_not_follow_the_control_steps():
    """It must look at every physics step of a control step in turn. See the design note."""
    in_steps = round(SENSORS['imu_period'] / DRIVE['physics_step'])
    control_step = round(1 / DRIVE['control_rate'] / DRIVE['physics_step'])
    assert in_steps * DRIVE['physics_step'] == pytest.approx(SENSORS['imu_period'])
    assert math.gcd(in_steps, control_step) == 1


def test_the_world_can_simulate_both_sensors():
    plugins = {plugin.get('name') for plugin in ET.parse(WORLD).getroot().findall('world/plugin')}
    assert {'gz::sim::systems::Sensors', 'gz::sim::systems::Imu'} <= plugins


def test_derived_numbers_match_the_note():
    front = ROBOT['body_length'] / 2 + note_numbers('Chosen numbers')['body_x']
    box = true_range(ROBOT['mount_x'], 0.0, 0.0)
    actual = {
        'scan_height': note_numbers('Derived numbers')['body_top_height'] + SENSORS['lidar_z'],
        'box_distance': box,
        'wall_distance': true_range(ROBOT['mount_x'], 0.0, -math.pi / 2),
        'blind_strip': SENSORS['lidar_min_range'] - (front - ROBOT['mount_x']),
        'scan_travel': DRIVE['max_speed'] / SENSORS['lidar_rate'],
        'scan_turn': math.degrees(DRIVE['max_turn_rate'] / SENSORS['lidar_rate']),
        'ray_gap': box * math.tau / SENSORS['lidar_samples'],
    }
    text = note('Derived numbers for the sensors')
    assert {k: f'{v:.{len(text[k].partition(".")[2])}f}' for k, v in actual.items()} == text
    assert actual['scan_height'] < DRIVE['obstacle_height']


def test_the_perfect_lidar_of_the_tests():
    """Rays with an answer that is easy to work out by hand."""
    corner = math.atan2(0.95, 0.5)
    for angle, expected in [
            (0.0, 1.8), (-math.pi / 2, 0.95), (math.pi / 4, math.sqrt(2) - 0.15),
            (math.pi / 2, math.inf), (math.pi, math.inf)]:
        assert true_range(0.0, 0.0, angle) == pytest.approx(expected)
    # The near end of the wall is at x = -0.5, y = -0.95.
    assert true_range(0.0, 0.0, corner - math.pi - 0.01) == math.inf
    assert true_range(0.0, 0.0, corner - math.pi + 0.01) == pytest.approx(1.07, abs=0.01)
