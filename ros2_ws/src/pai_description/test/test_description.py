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

import xml.etree.ElementTree as ET

import numpy as np
import pytest
from urdf_checks import inertia_tensor, measured_solid, origin, PAI_BOT, parse, tree_errors
from urdf_checks import URDF_DIR

LINKS = ['base_link', 'body_link', 'left_wheel_link', 'right_wheel_link', 'caster_link', 'sensor']
EVERY_FILE = [PAI_BOT, URDF_DIR / 'two_links.urdf', URDF_DIR / 'lesson03_mast.urdf.xacro']


@pytest.fixture(scope='module')
def robot():
    return parse(PAI_BOT)


@pytest.mark.parametrize('path', EVERY_FILE, ids=lambda path: path.name)
def test_file_expands_to_a_valid_tree(path):
    assert tree_errors(parse(path)) == []


def test_links_and_joint_types(robot):
    assert [link.get('name') for link in robot.findall('link')] == LINKS
    types = {joint.get('name'): joint.get('type') for joint in robot.findall('joint')}
    assert types == {
        'body_joint': 'fixed',
        'left_wheel_joint': 'continuous',
        'right_wheel_joint': 'continuous',
        'caster_joint': 'fixed',
        'sensor_joint': 'fixed',
    }


# Each case breaks the real robot in one way, to prove that the tree check notices.
def _missing_parent(robot):
    robot.find("joint[@name='sensor_joint']/parent").set('link', 'chassis')


def _two_parents(robot):
    robot.append(ET.fromstring(
        '<joint name="extra_joint" type="fixed">'
        '<parent link="body_link"/><child link="sensor"/></joint>'))


def _missing_child(robot):
    robot.remove(robot.find("link[@name='sensor']"))


def _two_roots(robot):
    robot.remove(robot.find("joint[@name='sensor_joint']"))


def _loop(robot):
    robot.find("joint[@name='body_joint']/parent").set('link', 'sensor')
    robot.find("joint[@name='sensor_joint']/parent").set('link', 'body_link')


@pytest.mark.parametrize('damage, message', [
    (_missing_parent, 'joint sensor_joint: parent chassis does not exist'),
    (_two_parents, 'link sensor has two parents: base_link and body_link'),
    (_missing_child, 'joint sensor_joint: child sensor does not exist'),
    (_two_roots, "expected one root, found ['base_link', 'sensor']"),
    (_loop, 'link body_link is part of a loop'),
])
def test_tree_check_finds_the_mistake(damage, message):
    robot = parse(PAI_BOT)
    damage(robot)
    assert message in tree_errors(robot)


def test_the_root_has_no_inertia(robot):
    assert robot.find("link[@name='base_link']/inertial") is None


@pytest.mark.parametrize('name', LINKS[1:])
def test_mass_and_inertia_match_the_shape(robot, name):
    link = robot.find(f"link[@name='{name}']")
    mass = float(link.find('inertial/mass').get('value'))
    assert mass > 0

    center, inertia_per_kg = measured_solid(link)
    assert np.allclose(origin(link.find('inertial'))[:3, 3], center, atol=1e-12)
    assert np.allclose(inertia_tensor(link), mass * inertia_per_kg, rtol=1e-9, atol=1e-15)


@pytest.mark.parametrize('name', LINKS[1:])
def test_visual_and_collision_are_the_same_shape(robot, name):
    link = robot.find(f"link[@name='{name}']")
    for part in ['origin', 'geometry']:
        seen, felt = (link.find(f'{kind}/{part}') for kind in ['visual', 'collision'])
        assert ET.tostring(seen).split() == ET.tostring(felt).split()


def test_wheels_turn_about_the_y_axis(robot):
    for name in ['left_wheel', 'right_wheel']:
        axis = robot.find(f"joint[@name='{name}_joint']/axis").get('xyz')
        assert axis == '0 1 0'
        # The wheel is widest around its axle, so that is its largest moment.
        assert np.argmax(np.diag(inertia_tensor(robot.find(f"link[@name='{name}_link']")))) == 1
