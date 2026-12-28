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

"""Helpers for the tests: the files of this package, and the numbers of the design note."""

from pathlib import Path
import re
import subprocess

PACKAGE = Path(__file__).resolve().parents[1]
WORLD = PACKAGE / 'worlds/pai_world.sdf'
BLOCK = PACKAGE / 'worlds/lesson04_block.sdf'
MODEL = PACKAGE / 'urdf/pai_bot_sim.urdf.xacro'
SENSOR_MODEL = PACKAGE / 'urdf/pai_bot_sensors.urdf.xacro'
CONTROLLERS = PACKAGE / 'config/controllers.yaml'
NOTE = PACKAGE.parents[2] / 'site/src/content/docs/project/pai-bot-design.md'


def note(heading):
    """Return {name: value as text} from the tables below one heading of the design note."""
    parts = re.split(r'^## ', NOTE.read_text(encoding='utf-8'), flags=re.MULTILINE)
    body = next(part for part in parts if part.startswith(heading + '\n'))
    return dict(re.findall(r'^\| `(\w+)` \| (-?[\d.]+) \|', body, flags=re.MULTILINE))


def note_numbers(heading):
    """Return the same table with the values as numbers."""
    return {name: float(value) for name, value in note(heading).items()}


def run(*command):
    """Run a program and return its result; a program that hangs fails the test."""
    return subprocess.run(command, capture_output=True, text=True, timeout=60)
