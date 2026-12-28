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

"""Check the world file: it is valid SDF, and its numbers are those of the design note."""

import xml.etree.ElementTree as ET

from files import BLOCK, note_numbers, run, WORLD
import pytest


def _numbers(text):
    return [float(value) for value in text.split()]


@pytest.fixture(scope='module')
def world():
    return ET.parse(WORLD).getroot().find('world')


@pytest.mark.parametrize('path', [WORLD, BLOCK], ids=lambda path: path.name)
def test_gazebo_accepts_the_file(path):
    result = run('gz', 'sdf', '-k', str(path))
    assert (result.returncode, result.stderr) == (0, '')
    assert 'Valid.' in result.stdout


def test_that_check_notices_a_broken_world(tmp_path):
    broken = tmp_path / 'broken.sdf'
    # Two models with one name.
    broken.write_text(WORLD.read_text().replace('<model name="wall">', '<model name="box">'))
    result = run('gz', 'sdf', '-k', str(broken))
    assert result.returncode != 0
    assert 'Valid.' not in result.stdout
    assert 'model with name[box] already exists' in result.stderr


def test_every_number_is_in_the_note(world):
    n = note_numbers('Chosen numbers for the simulation')
    half = n['obstacle_height'] / 2
    assert float(world.find('physics/max_step_size').text) == n['physics_step']
    assert float(world.find('physics/real_time_factor').text) == n['real_time_factor']
    size = world.find("model[@name='ground']/link/visual/geometry/plane/size").text
    assert _numbers(size) == [n['ground_size']] * 2
    friction = world.find("model[@name='ground']/link/collision/surface/friction/ode")
    assert [float(mu.text) for mu in friction] == [n['ground_friction']] * 2

    # The center of each obstacle is half its height up, so that it stands on the ground.
    expected = {
        'box': ([n['box_x'], 0.0, half],
                [n['box_side'], n['box_side'], n['obstacle_height']]),
        'cylinder': ([n['cylinder_x'], n['cylinder_y'], half],
                     [n['cylinder_radius'], n['obstacle_height']]),
        'wall': ([n['wall_x'], n['wall_y'], half],
                 [n['wall_length'], n['wall_thickness'], n['obstacle_height']]),
    }
    models = {model.get('name'): model for model in world.findall('model')}
    assert set(models) == {'ground', *expected}
    for name, (center, sizes) in expected.items():
        assert _numbers(models[name].find('pose').text) == [*center, 0.0, 0.0, 0.0], name
        shape = models[name].find('link/collision/geometry')[0]
        assert [v for part in shape for v in _numbers(part.text)] == sizes, name


def test_what_you_see_is_what_you_hit(world):
    for model in world.findall('model'):
        if model.get('name') == 'ground':
            continue
        seen, felt = (model.find(f'link/{kind}/geometry') for kind in ['visual', 'collision'])
        assert ET.tostring(seen).split() == ET.tostring(felt).split(), model.get('name')


def test_nothing_in_the_world_moves(world):
    assert all(model.find('static').text == 'true' for model in world.findall('model'))
