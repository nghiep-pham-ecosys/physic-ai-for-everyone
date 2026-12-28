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

"""Read the size of the drive wheels from a robot description."""

import math
import xml.etree.ElementTree as ET


def wheel_size(urdf):
    """
    Return the wheel radius and the distance between the wheel centers.

    The controller needs both. Reading them here keeps the robot description their
    only home. The argument is plain URDF, after xacro has expanded it.
    """
    robot = ET.fromstring(urdf)
    radii, centers = [], []
    for side in ['left', 'right']:
        shape = robot.find(f"link[@name='{side}_wheel_link']/collision/geometry/cylinder")
        place = robot.find(f"joint[@name='{side}_wheel_joint']/origin")
        if shape is None or place is None:
            raise ValueError(f'the description has no {side} wheel')
        radii.append(float(shape.get('radius')))
        centers.append([float(value) for value in place.get('xyz').split()])
    if radii[0] != radii[1]:
        raise ValueError(f'the wheels have different radii: {radii[0]} and {radii[1]}')
    return radii[0], math.dist(*centers)
