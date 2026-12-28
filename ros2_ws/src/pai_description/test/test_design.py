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

"""Compare the xacro file with the design note, and check that the design works."""

from pathlib import Path
import re

import numpy as np
import pytest
from urdf_checks import center_of_mass, inertia_tensor, link_pose, numbers, PAI_BOT, parse

NOTE = Path(__file__).resolve().parents[4] / 'site/src/content/docs/project/pai-bot-design.md'
GRAVITY = 9.81


def _note_section(heading):
    """Return {name: value as text} from the tables below one heading of the note."""
    section = re.split(r'^## ', NOTE.read_text(encoding='utf-8'), flags=re.MULTILINE)
    body = next(part for part in section if part.startswith(heading + '\n'))
    return dict(re.findall(r'^\| `(\w+)` \| (-?[\d.]+) \|', body, flags=re.MULTILINE))


def _box(robot, name):
    return numbers(robot.find(f"link[@name='{name}']/collision/geometry/box").get('size'))


def _brake_limits(robot):
    """Return the tipping deceleration, without and with the spin of the wheels."""
    mass, center = center_of_mass(robot)
    radius = _wheel(robot, 'radius')
    height = center[2] + radius
    spin = sum(
        inertia_tensor(robot.find(f"link[@name='{side}_wheel_link']"))[1, 1] / radius
        for side in ['left', 'right'])
    pull = -mass * GRAVITY * center[0]
    return pull / (mass * height), pull / (mass * height + spin)


def _wheel(robot, size):
    return float(robot.find(
        "link[@name='left_wheel_link']/collision/geometry/cylinder").get(size))


def _caster_radius(robot):
    return float(robot.find("link[@name='caster_link']/collision/geometry/sphere").get('radius'))


@pytest.fixture
def robot():
    return parse(PAI_BOT)


def test_every_number_is_in_the_note_and_in_the_xacro_file():
    plain = re.findall(
        r'<xacro:property name="(\w+)" value="(-?[\d.]+)"/>', PAI_BOT.read_text(encoding='utf-8'))
    note = {**_note_section('Approved numbers'), **_note_section('Chosen numbers')}
    assert len(plain) == len(dict(plain)) == 16
    assert {k: float(v) for k, v in plain} == {k: float(v) for k, v in note.items()}


def test_no_number_is_hidden_in_the_body_of_the_xacro_file():
    text = PAI_BOT.read_text(encoding='utf-8')
    text = re.sub(r'<xacro:property.*?/>|<color.*?/>|<!--.*?-->|<\?xml.*?\?>', '', text,
                  flags=re.DOTALL)
    assert re.findall(r'\d+\.\d+', text) == []


def test_derived_numbers_match_the_note(robot):
    mass, center = center_of_mass(robot)
    radius = _wheel(robot, 'radius')
    body, body_z = _box(robot, 'body_link'), link_pose(robot, 'body_link')[2, 3]
    axle_y = link_pose(robot, 'left_wheel_link')[1, 3]
    caster_x = link_pose(robot, 'caster_link')[0, 3]
    brake, brake_with_spin = _brake_limits(robot)
    actual = {
        'body_bottom_height': radius + body_z - body[2] / 2,
        'body_top_height': radius + body_z + body[2] / 2,
        'wheel_clearance': axle_y - _wheel(robot, 'length') / 2 - body[1] / 2,
        'total_mass': mass,
        'com_x': center[0],
        'com_height': center[2] + radius,
        'caster_share': center[0] / caster_x,
        'brake_limit': brake,
        'brake_limit_with_wheels': brake_with_spin,
    }

    # The rejected layout: the same robot with the body centered on the wheel axis.
    joint = robot.find("joint[@name='body_joint']/origin")
    joint.set('xyz', ' '.join(['0', *joint.get('xyz').split()[1:]]))
    actual['centered_com_x'] = center_of_mass(robot)[1][0]
    actual['centered_brake_limit'] = _brake_limits(robot)[0]

    note = _note_section('Derived numbers')
    rounded = {k: f'{v:.{len(note[k].partition(".")[2])}f}' for k, v in actual.items()}
    assert rounded == note


def test_the_brake_limit_is_where_the_caster_load_reaches_zero(robot):
    """Balance the torques about the wheel contact line, one link at a time."""
    decel = _brake_limits(robot)[0]
    ground = -_wheel(robot, 'radius')
    torque = 0.0
    for name in ['body_link', 'left_wheel_link', 'right_wheel_link', 'caster_link', 'sensor']:
        link = robot.find(f"link[@name='{name}']")
        mass = float(link.find('inertial/mass').get('value'))
        x, _, z = link_pose(robot, name)[:3, 3]
        if name == 'sensor':
            z += _box(robot, name)[2] / 2
        # Gravity holds the caster down; braking lifts it.
        torque += mass * (GRAVITY * -x - decel * (z - ground))
    assert torque == pytest.approx(0.0, abs=1e-9)


def test_wheels_and_caster_stand_on_the_same_ground(robot):
    ground = link_pose(robot, 'left_wheel_link')[2, 3] - _wheel(robot, 'radius')
    caster = link_pose(robot, 'caster_link')[2, 3]
    assert caster - _caster_radius(robot) == pytest.approx(ground, abs=1e-12)


def test_the_body_rests_on_the_caster_and_clears_the_wheels(robot):
    pose, size = link_pose(robot, 'body_link'), _box(robot, 'body_link')
    low, high = pose[:3, 3] - size / 2, pose[:3, 3] + size / 2
    caster = link_pose(robot, 'caster_link')[:3, 3]
    assert low[2] == pytest.approx(caster[2] + _caster_radius(robot), abs=1e-12)
    assert low[0] < caster[0] < high[0]
    for side in ['left', 'right']:
        inner = abs(link_pose(robot, f'{side}_wheel_link')[1, 3]) - _wheel(robot, 'length') / 2
        assert inner - high[1] > 0.004


def test_the_sensor_mount_stands_on_the_body(robot):
    body, body_size = link_pose(robot, 'body_link')[:3, 3], _box(robot, 'body_link')
    mount, mount_size = link_pose(robot, 'sensor')[:3, 3], _box(robot, 'sensor')
    assert mount[2] == pytest.approx(body[2] + body_size[2] / 2, abs=1e-12)
    assert np.all(np.abs(mount - body)[:2] + mount_size[:2] / 2 <= body_size[:2] / 2)
