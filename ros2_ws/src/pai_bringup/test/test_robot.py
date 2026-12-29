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

"""Check the simulated robot and its controllers against each other and the design note."""

from pathlib import Path
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_share_directory
from files import CONTROLLERS, MODEL, note, note_numbers, run, WORLD
from pai_bringup.wheels import wheel_size
import pytest
import yaml

GRAVITY = 9.81


@pytest.fixture(scope='module')
def urdf():
    result = run('xacro', str(MODEL))
    assert result.returncode == 0, result.stderr
    assert result.stderr == ''
    return result.stdout


@pytest.fixture(scope='module')
def robot(urdf):
    return ET.fromstring(urdf)


@pytest.fixture(scope='module')
def drive():
    config = yaml.safe_load(CONTROLLERS.read_text())
    return config['diff_drive_controller']['ros__parameters']


def test_the_robot_is_the_one_of_lesson_03(robot):
    path = Path(get_package_share_directory('pai_description')) / 'urdf/pai_bot.urdf.xacro'
    plain = ET.fromstring(run('xacro', str(path)).stdout)
    for kind in ['link', 'joint']:
        before, after = ([ET.canonicalize(ET.tostring(item), strip_text=True)
                          for item in source.findall(kind)] for source in (plain, robot))
        assert len(before) > 0
        assert after == before


def test_ros2_control_names_the_joints_that_can_move(robot):
    moving = {j.get('name') for j in robot.findall('joint') if j.get('type') != 'fixed'}
    controlled = robot.findall('ros2_control/joint')
    assert {joint.get('name') for joint in controlled} == moving
    for joint in controlled:
        assert [i.get('name') for i in joint.findall('command_interface')] == ['velocity']
        assert [i.get('name') for i in joint.findall('state_interface')] == [
            'position', 'velocity']


def test_the_controller_names_joints_and_frames_that_exist(robot, drive):
    joints = {joint.get('name') for joint in robot.findall('ros2_control/joint')}
    named = drive['left_wheel_names'] + drive['right_wheel_names']
    assert len(named) == len(set(named)) == 2
    assert set(named) <= joints, f'{set(named) - joints} is not in the robot description'
    assert drive['base_frame_id'] in {link.get('name') for link in robot.findall('link')}

    # Left is left: y points to the left of the robot.
    def side(name):
        return float(robot.find(f"joint[@name='{name}']/origin").get('xyz').split()[1])
    assert side(drive['left_wheel_names'][0]) > 0 > side(drive['right_wheel_names'][0])


def test_the_plugin_loads_the_controller_file(robot):
    plugin = robot.find('gazebo/plugin')
    assert plugin.get('name') == 'gz_ros2_control::GazeboSimROS2ControlPlugin'
    loaded = Path(plugin.find('parameters').text)
    assert loaded.read_text() == CONTROLLERS.read_text()


def test_the_wheel_size_has_one_home(urdf, drive):
    approved = note_numbers('Approved numbers')
    assert wheel_size(urdf) == pytest.approx(
        (approved['wheel_radius'], approved['wheel_separation']))
    assert not {'wheel_radius', 'wheel_separation'} & set(drive)


def test_the_odometry_settings_are_those_of_the_note(drive):
    n = note_numbers('Chosen numbers for the odometry')
    xy, yaw, other = n['pose_variance_xy'], n['pose_variance_yaw'], n['other_variance']
    assert drive['wheel_separation_multiplier'] == n['separation_factor']
    assert drive['pose_covariance_diagonal'] == [xy, xy, other, other, other, yaw]
    assert drive['twist_covariance_diagonal'] == [
        n['twist_variance_x'], other, other, other, other, n['twist_variance_yaw']]


@pytest.mark.parametrize('old, new, message', [
    ('left_wheel_joint', 'left_joint', 'has no left wheel'),
    ('<cylinder length="0.03" radius="0.05"/>', '<sphere radius="0.05"/>', 'has no left wheel'),
])
def test_a_missing_wheel_is_an_error(urdf, old, new, message):
    assert old in urdf
    with pytest.raises(ValueError, match=message):
        wheel_size(urdf.replace(old, new))


def test_two_different_wheels_are_an_error(robot):
    changed = ET.fromstring(ET.tostring(robot))
    changed.find("link[@name='left_wheel_link']/collision/geometry/cylinder").set('radius', '1')
    with pytest.raises(ValueError, match='different radii'):
        wheel_size(ET.tostring(changed))


def test_the_limits_are_those_of_the_note(drive):
    n = note_numbers('Chosen numbers for the simulation')
    manager = yaml.safe_load(CONTROLLERS.read_text())['controller_manager']['ros__parameters']
    assert manager['update_rate'] == n['control_rate']
    assert drive['publish_rate'] == n['odom_rate']
    assert drive['cmd_vel_timeout'] == n['command_timeout']
    for axis, speed, accel in [('linear.x', 'max_speed', 'max_accel'),
                               ('angular.z', 'max_turn_rate', 'max_turn_accel')]:
        found = {name.rpartition('.')[2]: value for name, value in drive.items()
                 if name.startswith(axis)}
        assert found == {
            'max_velocity': n[speed], 'min_velocity': -n[speed],
            'max_acceleration': n[accel], 'max_deceleration': -n[accel]}


def test_derived_numbers_match_the_note(robot, drive):
    speed, accel = drive['linear.x.max_velocity'], -drive['linear.x.max_deceleration']
    # The design tests of pai_description compute this limit from the description.
    limit = note_numbers('Derived numbers')['brake_limit_with_wheels']
    body = robot.find("link[@name='body_link']/collision/geometry/box").get('size').split()
    body_x = robot.find("joint[@name='body_joint']/origin").get('xyz').split()[0]
    front = float(body_x) + float(body[0]) / 2
    box = ET.parse(WORLD).getroot().find("world/model[@name='box']")
    box_front = (float(box.find('pose').text.split()[0])
                 - float(box.find('link/collision/geometry/box/size').text.split()[0]) / 2)
    stop = speed**2 / (2 * accel)
    actual = {
        'brake_margin': limit / accel,
        'grip_needed': accel / GRAVITY,
        'stop_distance': stop,
        'timeout_distance': speed * drive['cmd_vel_timeout'] + stop,
        'free_path': box_front - front,
    }
    text = note('Derived numbers for the simulation')
    assert {k: f'{v:.{len(text[k].partition(".")[2])}f}' for k, v in actual.items()} == text
    assert accel < limit / 2, 'keep a margin below the braking limit'


def test_friction_reaches_the_shapes_in_gazebo(tmp_path, urdf):
    """Convert the description as Gazebo does; it merges links that are fixed together."""
    path = tmp_path / 'robot.urdf'
    path.write_text(urdf)
    result = run('gz', 'sdf', '-p', str(path))
    shapes = ET.fromstring(result.stdout).findall('model/link/collision')
    found = {}
    for shape in shapes:
        mu = shape.find('surface/friction/ode/mu')
        if mu is not None:
            mu2 = shape.find('surface/friction/ode/mu2')
            assert mu.text == mu2.text
            found[shape.get('name')] = float(mu.text)
    n = note_numbers('Chosen numbers for the simulation')
    assert len(shapes) == 5
    assert len(found) == 3
    for part, value in [('left_wheel_link', n['wheel_friction']),
                        ('right_wheel_link', n['wheel_friction']),
                        ('caster_link', n['caster_friction'])]:
        assert [v for name, v in found.items() if part in name] == [value], found
