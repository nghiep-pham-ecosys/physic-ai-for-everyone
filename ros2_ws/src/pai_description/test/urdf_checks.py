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

"""Helpers for the tests: expand a xacro file, check its tree, measure its parts."""

from collections import Counter
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

import numpy as np

URDF_DIR = Path(__file__).resolve().parents[1] / 'urdf'
PAI_BOT = URDF_DIR / 'pai_bot.urdf.xacro'


def expand(path):
    """Run xacro on a file and return the URDF text. Any error or warning fails."""
    result = subprocess.run(['xacro', str(path)], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert result.stderr == '', result.stderr
    return result.stdout


def parse(path):
    """Expand a file and return its <robot> element."""
    return ET.fromstring(expand(path))


def tree_errors(robot):
    """Return one message per mistake in the link tree; an empty list means valid."""
    errors = []
    names = [link.get('name') for link in robot.findall('link')]
    joint_names = [joint.get('name') for joint in robot.findall('joint')]
    for kind, found in [('link', names), ('joint', joint_names)]:
        errors += [f'{kind} {n} is defined {c} times' for n, c in Counter(found).items() if c > 1]

    parent_of = {}
    for joint in robot.findall('joint'):
        parent = joint.find('parent').get('link')
        child = joint.find('child').get('link')
        for role, link in [('parent', parent), ('child', child)]:
            if link not in names:
                errors.append(f'joint {joint.get("name")}: {role} {link} does not exist')
        if child in parent_of:
            errors.append(f'link {child} has two parents: {parent_of[child]} and {parent}')
        parent_of[child] = parent

    roots = [name for name in names if name not in parent_of]
    if len(roots) != 1:
        errors.append(f'expected one root, found {roots}')

    for name in names:
        seen = set()
        while name in parent_of and name not in seen:
            seen.add(name)
            name = parent_of[name]
        if name in seen:
            errors.append(f'link {name} is part of a loop')
            break
    return errors


def numbers(text):
    """Turn '1 2 3' into an array."""
    return np.array([float(value) for value in text.split()])


def origin(element):
    """Return the 4x4 matrix of the <origin> inside a joint, collision or inertial block."""
    found = element.find('origin')
    pose = np.eye(4)
    if found is not None:
        roll, pitch, yaw = numbers(found.get('rpy', '0 0 0'))
        cr, sr, cp, sp = np.cos(roll), np.sin(roll), np.cos(pitch), np.sin(pitch)
        cy, sy = np.cos(yaw), np.sin(yaw)
        about_x = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        about_y = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
        about_z = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
        pose[:3, :3] = about_z @ about_y @ about_x
        pose[:3, 3] = numbers(found.get('xyz', '0 0 0'))
    return pose


def link_pose(robot, name):
    """Return the 4x4 pose of a link in the root link, with every joint at zero."""
    pose = np.eye(4)
    joints = {joint.find('child').get('link'): joint for joint in robot.findall('joint')}
    while name in joints:
        pose = origin(joints[name]) @ pose
        name = joints[name].find('parent').get('link')
    return pose


def center_of_mass(robot):
    """Return the total mass and its center in the root link."""
    masses, centers = [], []
    for link in robot.findall('link'):
        inertial = link.find('inertial')
        if inertial is not None:
            masses.append(float(inertial.find('mass').get('value')))
            centers.append((link_pose(robot, link.get('name')) @ origin(inertial))[:3, 3])
    return sum(masses), np.average(centers, axis=0, weights=masses)


def inertia_tensor(link):
    """Return the inertia written in the URDF, turned into the axes of the link."""
    inertial = link.find('inertial')
    value = {key: float(text) for key, text in inertial.find('inertia').attrib.items()}
    tensor = np.array([
        [value['ixx'], value['ixy'], value['ixz']],
        [value['ixy'], value['iyy'], value['iyz']],
        [value['ixz'], value['iyz'], value['izz']]])
    turn = origin(inertial)[:3, :3]
    return turn @ tensor @ turn.T


def measured_solid(link):
    """
    Return the center and the inertia per kilogram of the collision shape.

    This does not use the textbook formulas. It adds up the shape point by point, with
    Gauss-Legendre points that are exact for the polynomials that occur here.
    """
    collision = link.find('collision')
    shape = collision.find('geometry')[0]
    nodes, weights = np.polynomial.legendre.leggauss(4)
    around = np.arange(16) * 2 * np.pi / 16

    if shape.tag == 'box':
        half = numbers(shape.get('size')) / 2
        a, b, c = np.meshgrid(nodes, nodes, nodes, indexing='ij')
        points = np.stack([a * half[0], b * half[1], c * half[2]], axis=-1)
        weight = np.einsum('i,j,k->ijk', weights, weights, weights)
    elif shape.tag == 'cylinder':
        radii = float(shape.get('radius')) * (nodes + 1) / 2
        r, t, z = np.meshgrid(
            radii, around, nodes * float(shape.get('length')) / 2, indexing='ij')
        points = np.stack([r * np.cos(t), r * np.sin(t), z], axis=-1)
        weight = np.einsum('i,j,k->ijk', weights * radii, np.ones(16), weights)
    elif shape.tag == 'sphere':
        radii = float(shape.get('radius')) * (nodes + 1) / 2
        r, t, u = np.meshgrid(radii, around, nodes, indexing='ij')
        flat = r * np.sqrt(1 - u**2)
        points = np.stack([flat * np.cos(t), flat * np.sin(t), r * u], axis=-1)
        weight = np.einsum('i,j,k->ijk', weights * radii**2, np.ones(16), weights)
    else:
        raise ValueError(f'no rule for the shape {shape.tag}')

    points = points.reshape(-1, 3)
    weight = weight.ravel() / weight.sum()
    squares = np.einsum('i,ij,ij->', weight, points, points)
    tensor = squares * np.eye(3) - np.einsum('i,ij,ik->jk', weight, points, points)
    pose = origin(collision)
    return pose[:3, 3], pose[:3, :3] @ tensor @ pose[:3, :3].T
