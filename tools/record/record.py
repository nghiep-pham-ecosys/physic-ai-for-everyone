#!/usr/bin/env python3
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
Step 1 of a recording: run the simulation of a lesson with a camera in its world.

Writes one PNG per camera image, and recording.json with the camera, the true poses of the
robot and, for lesson 05, every scan. The camera is added to a temporary copy of the world,
so the lessons never have it. Runs in the development image; README.md shows the commands.
"""

import argparse
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ElementTree

import cv2
from gz.msgs10.image_pb2 import Image
from gz.transport13 import Node as GazeboNode
import numpy as np
from sensor_msgs.msg import LaserScan
import xacro

REPOSITORY = Path(__file__).resolve().parents[2]
BRINGUP = REPOSITORY / 'ros2_ws/src/pai_bringup'
sys.path.insert(0, str(BRINGUP / 'test'))
from simulation import Simulation  # noqa: E402, I100 (the helper of the simulation tests)

FRAME_RATE = 25  # images per second of simulation time
WIDTH, HEIGHT = 800, 450
FIELD_OF_VIEW = 1.05  # rad, horizontal
CAMERA_TOPIC = 'recording_camera'
STILL_S = 1.0  # the robot stands still for this long at the start and at the end

# Where the camera is and which point it looks at, in the world. Lesson 04 is seen from the
# side, so that the gap to the box shows. Lesson 05 is seen from behind the robot, so that the
# camera sees almost every surface that the lidar sees.
VIEWS = {
    '04': ((-1.4, 2.0, 1.7), (0.85, -0.1, 0.1)),
    '05': ((-2.2, 0.5, 1.9), (0.75, 0.0, 0.1)),
}
LAUNCH_FILES = {'04': 'sim.launch.py', '05': 'sensors.launch.py'}


def camera_angles(eye, target):
    """Return (pitch, yaw) of a camera at eye that looks at target. Pitch down is positive."""
    x, y, z = (b - a for a, b in zip(eye, target))
    return math.atan2(-z, math.hypot(x, y)), math.atan2(y, x)


def world_with_camera(eye, pitch, yaw):
    """Return the world of the lessons as text, plus a camera and shadows."""
    tree = ElementTree.parse(BRINGUP / 'worlds/pai_world.sdf')
    world = tree.getroot().find('world')
    ElementTree.SubElement(world.find('light'), 'cast_shadows').text = 'true'
    pose = ' '.join(str(value) for value in (*eye, 0, pitch, yaw))
    world.append(ElementTree.fromstring(f"""
        <model name="recording_camera">
          <static>true</static>
          <pose>{pose}</pose>
          <link name="link">
            <sensor name="camera" type="camera">
              <topic>{CAMERA_TOPIC}</topic>
              <update_rate>{FRAME_RATE}</update_rate>
              <camera>
                <horizontal_fov>{FIELD_OF_VIEW}</horizontal_fov>
                <image>
                  <width>{WIDTH}</width><height>{HEIGHT}</height><format>R8G8B8</format>
                  <anti_aliasing>4</anti_aliasing>
                </image>
                <clip><near>0.1</near><far>30</far></clip>
              </camera>
            </sensor>
          </link>
        </model>"""))
    return ElementTree.tostring(tree.getroot(), encoding='unicode')


def lidar_in_base():
    """Return where the lidar is, seen from base_link: the sum of the two joints on the way."""
    urdf = xacro.process_file(str(BRINGUP / 'urdf/pai_bot_sensors.urdf.xacro')).toxml()
    joints = {j.get('name'): j for j in ElementTree.fromstring(urdf).findall('joint')}
    offsets = [[float(value) for value in joints[name].find('origin').get('xyz').split()]
               for name in ('sensor_joint', 'lidar_joint')]
    return [sum(axis) for axis in zip(*offsets)]


def drive_and_turn(simulation):
    """Lesson 04: drive towards the box, brake about 0.5 m before it, turn left."""
    simulation.drive(0.4, 0.0, 3.0)
    simulation.drive(0.0, 1.0, math.pi / 2)


def turn_once(simulation):
    """Lesson 05: turn left once around, and stop where the turn began."""
    turned, last = 0.0, simulation.truth[-1].yaw
    # The controller brakes at 3 rad/s^2, so from 1 rad/s it still turns 1/6 rad.
    simulation.command = (0.0, 1.0)

    def nearly_around():
        nonlocal turned, last
        yaw = simulation.truth[-1].yaw
        turned += (yaw - last + math.pi) % (2 * math.pi) - math.pi
        last = yaw
        return turned >= 2 * math.pi - 1 / 6

    simulation.wait(nearly_around, 'one full turn')
    simulation.command = (0.0, 0.0)
    simulation.run_for(0.5)
    simulation.command = None


def seconds(stamp):
    """Turn a time stamp of ROS 2 or Gazebo into seconds."""
    return stamp.sec + getattr(stamp, 'nsec', getattr(stamp, 'nanosec', 0)) * 1e-9


def check_frames(times):
    """Fail if an image is missing, because the video would jump."""
    if len(times) < 2:
        sys.exit('error: no images arrived from the camera')
    steps = np.diff(times)
    if np.abs(steps - 1 / FRAME_RATE).max() > 1e-4:
        sys.exit(f'error: images are missing, the longest gap is {steps.max():.3f} s')


def main():
    """Record one lesson."""
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument('lesson', choices=sorted(VIEWS))
    parser.add_argument('output', type=Path, help='a new or empty directory')
    options = parser.parse_args()
    output = options.output
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        sys.exit(f'error: {output} is not empty')

    os.environ.pop('DISPLAY', None)  # Gazebo then draws in memory
    eye, target = VIEWS[options.lesson]
    pitch, yaw = camera_angles(eye, target)
    images, scans = {}, []

    def on_image(msg):
        stamp = seconds(msg.header.stamp)
        pixels = np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.width, 3)
        path = output / f'{round(stamp * 1000):08d}.png'
        cv2.imwrite(str(path), pixels[:, :, ::-1])  # OpenCV wants blue first
        images[stamp] = path

    def on_scan(msg):
        scans.append({
            'time': seconds(msg.header.stamp), 'angle_min': msg.angle_min,
            'angle_increment': msg.angle_increment,
            # JSON has no inf, so a ray that hit nothing becomes null.
            'ranges': [r if msg.range_min <= r <= msg.range_max else None for r in msg.ranges]})

    with tempfile.TemporaryDirectory() as work:
        world = Path(work) / 'world.sdf'
        world.write_text(world_with_camera(eye, pitch, yaw))
        simulation = Simulation(
            int(os.environ.get('ROS_DOMAIN_ID', 0)), Path(work) / 'launch.log',
            f'world:={world}', launch_file=LAUNCH_FILES[options.lesson])
        try:
            camera = GazeboNode()  # in the partition that Simulation has just chosen
            camera.subscribe(Image, CAMERA_TOPIC, on_image)
            simulation.node.create_subscription(LaserScan, '/scan', on_scan, 50)
            simulation.wait_until_ready()
            simulation.wait(lambda: images, 'an image from the camera')
            if options.lesson == '05':
                simulation.wait(lambda: scans, 'a scan')
            simulation.run_for(1.0)
            start = simulation.now
            simulation.run_for(STILL_S)
            {'04': drive_and_turn, '05': turn_once}[options.lesson](simulation)
            simulation.run_for(STILL_S)
            end = simulation.now
            simulation.run_for(0.3)  # for images and scans that are still on their way
            truth = list(simulation.truth)
        finally:
            simulation.stop()

    kept = sorted(t for t in images if start <= t <= end)
    for stamp in set(images) - set(kept):
        images[stamp].unlink()
    check_frames(kept)
    (output / 'recording.json').write_text(json.dumps({
        'lesson': options.lesson, 'frame_rate': FRAME_RATE,
        'camera': {'eye': eye, 'pitch': pitch, 'yaw': yaw, 'width': WIDTH, 'height': HEIGHT,
                   'field_of_view': FIELD_OF_VIEW},
        'lidar_in_base': lidar_in_base(),
        'frames': [{'time': t, 'file': images[t].name} for t in kept],
        'poses': [p._asdict() for p in truth if start - 0.5 <= p.time <= end + 0.3],
        'scans': [s for s in scans if start - 0.5 <= s['time'] <= end],
    }))
    last = truth[-1]
    print(f'{len(kept)} images, {kept[-1] - kept[0] + 1 / FRAME_RATE:.2f} s; the robot ended at '
          f'x={last.x:.3f} y={last.y:.3f} yaw={last.yaw:.3f}')


if __name__ == '__main__':
    main()
