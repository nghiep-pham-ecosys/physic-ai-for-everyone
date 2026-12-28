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

"""Check the solutions of exercises 1 and 3 of lesson 03."""

import shutil

import numpy as np
from urdf_checks import inertia_tensor, link_pose, PAI_BOT, parse, tree_errors, URDF_DIR


def test_add_a_part_puts_the_mast_on_the_sensor_mount():
    robot = parse(URDF_DIR / 'lesson03_mast.urdf.xacro')
    assert tree_errors(robot) == []
    assert robot.find("joint[@name='mast_joint']/parent").get('link') == 'sensor'
    assert robot.find("joint[@name='mast_joint']").get('type') == 'fixed'
    assert np.allclose(link_pose(robot, 'mast')[:3, 3], [0.10, 0.0, 0.12])


def _with_wheel_radius(folder, radius):
    """Copy the urdf folder and change the one line that holds the wheel radius."""
    shutil.copytree(URDF_DIR, folder)
    path = folder / PAI_BOT.name
    line = '<xacro:property name="wheel_radius" value="{}"/>'
    text = path.read_text(encoding='utf-8')
    assert text.count(line.format('0.05')) == 1
    path.write_text(text.replace(line.format('0.05'), line.format(radius)), encoding='utf-8')
    return parse(path)


def test_one_number_once_moves_every_part_that_depends_on_it(tmp_path):
    before = parse(PAI_BOT)
    after = _with_wheel_radius(tmp_path / 'urdf', '0.06')
    assert tree_errors(after) == []

    for side in ['left', 'right']:
        name = f"link[@name='{side}_wheel_link']"
        for kind in ['visual', 'collision']:
            shape = after.find(f'{name}/{kind}/geometry/cylinder')
            assert shape.get('radius') == '0.06'
        # The moment about the axle grows with the square of the radius.
        ratio = inertia_tensor(after.find(name))[1, 1] / inertia_tensor(before.find(name))[1, 1]
        assert np.isclose(ratio, (0.06 / 0.05)**2)

    # base_link rides 1 cm higher, so the ground-bound parts sit 1 cm lower inside it.
    for name in ['body_link', 'caster_link', 'sensor']:
        moved = link_pose(after, name)[:3, 3] - link_pose(before, name)[:3, 3]
        assert np.allclose(moved, [0.0, 0.0, -0.01]), name
    for name in ['left_wheel_link', 'right_wheel_link']:
        assert np.allclose(link_pose(after, name), link_pose(before, name)), name
