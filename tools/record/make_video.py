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
Step 2 of a recording: turn the images of record.py into a video and a still picture.

For lesson 05 it draws the newest scan on every image. Each point is placed from recorded
numbers only: the ranges of the scan, and the true pose of the robot when the scan was taken.
Needs Pillow and imageio-ffmpeg (it brings its own ffmpeg); README.md shows the commands.
"""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

import imageio_ffmpeg
from PIL import Image, ImageDraw

RAY_COLOR = (255, 214, 0, 70)
POINT_COLOR = (255, 230, 0, 255)
OUTLINE_COLOR = (40, 30, 0, 255)
SCALE = 3  # draw larger and shrink, so that lines have smooth edges
MAX_BYTES = 2_000_000


class Camera:
    """Where a point of the world appears in the picture (pinhole model)."""

    def __init__(self, eye, pitch, yaw, width, height, field_of_view):
        """Take the numbers with which the picture was recorded."""
        self._eye, self._pitch, self._yaw = eye, pitch, yaw
        self._width, self._height = width, height
        self._focal = width / 2 / math.tan(field_of_view / 2)

    def pixel(self, x, y, z):
        """Return (column, row), or None for a point that is not in front of the camera."""
        x, y, z = (a - b for a, b in zip((x, y, z), self._eye))
        # Undo the yaw, then the pitch: x is now ahead of the camera, y left and z up.
        x, y = (x * math.cos(self._yaw) + y * math.sin(self._yaw),
                y * math.cos(self._yaw) - x * math.sin(self._yaw))
        x, z = (x * math.cos(self._pitch) - z * math.sin(self._pitch),
                z * math.cos(self._pitch) + x * math.sin(self._pitch))
        if x < 0.1:
            return None
        return self._width / 2 - self._focal * y / x, self._height / 2 - self._focal * z / x


def pose_at(poses, time):
    """Return (x, y, z, yaw) of base_link at a time, between the two nearest poses."""
    for before, after in zip(poses, poses[1:]):
        if before['time'] <= time <= after['time']:
            part = (time - before['time']) / ((after['time'] - before['time']) or 1.0)
            turn = (after['yaw'] - before['yaw'] + math.pi) % (2 * math.pi) - math.pi
            position = [before[k] + part * (after[k] - before[k]) for k in 'xyz']
            return (*position, before['yaw'] + part * turn)
    sys.exit(f'error: no pose of the robot at {time:.3f} s')


def scan_in_world(scan, poses, lidar_in_base):
    """Return where the lidar is and the points that it measured, all as (x, y, z)."""
    x, y, z, yaw = pose_at(poses, scan['time'])
    ahead, left, up = lidar_in_base
    x, y = (x + ahead * math.cos(yaw) - left * math.sin(yaw),
            y + ahead * math.sin(yaw) + left * math.cos(yaw))
    z += up
    points = []
    for index, distance in enumerate(scan['ranges']):
        if distance is not None:  # this ray hit something
            angle = yaw + scan['angle_min'] + index * scan['angle_increment']
            points.append((x + distance * math.cos(angle), y + distance * math.sin(angle), z))
    return (x, y, z), points


def draw_scan(picture, camera, lidar, points):
    """Draw one thin line for each ray that hit something, and a dot where it ended."""
    layer = Image.new('RGBA', [SCALE * side for side in picture.size], (*RAY_COLOR[:3], 0))
    draw = ImageDraw.Draw(layer)

    def place(point):
        pixel = camera.pixel(*point)
        return pixel and tuple(SCALE * value for value in pixel)

    start = place(lidar)
    ends = [pixel for pixel in map(place, points) if pixel]
    for end in ends:
        draw.line([start, end], fill=RAY_COLOR, width=SCALE)
    for radius, color in ((2.6, OUTLINE_COLOR), (1.8, POINT_COLOR)):
        for column, row in ends:
            r = radius * SCALE
            draw.ellipse([column - r, row - r, column + r, row + r], fill=color)
    small = layer.resize(picture.size, Image.Resampling.LANCZOS)
    return Image.alpha_composite(picture.convert('RGBA'), small).convert('RGB')


def pictures(directory, recording):
    """Yield the images in order, with the newest scan if the recording has scans."""
    camera = Camera(**recording['camera'])
    for frame in recording['frames']:
        with Image.open(directory / frame['file']) as opened:
            picture = opened.convert('RGB')
        seen = [s for s in recording['scans'] if s['time'] <= frame['time'] + 1e-6]
        if recording['scans']:
            if not seen or frame['time'] - seen[-1]['time'] > 0.15:
                sys.exit(f"error: no fresh scan at {frame['time']:.3f} s")
            lidar, points = scan_in_world(
                seen[-1], recording['poses'], recording['lidar_in_base'])
            picture = draw_scan(picture, camera, lidar, points)
        yield picture


def main():
    """Write NAME.mp4 and NAME.jpg."""
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument('recording', type=Path, help='the directory that record.py wrote')
    parser.add_argument('output', type=Path, help='the video, a path that ends in .mp4')
    options = parser.parse_args()
    recording = json.loads((options.recording / 'recording.json').read_text())
    size = '{width}x{height}'.format(**recording['camera'])

    # H.264 with yuv420p plays in every current browser. faststart puts the index first,
    # so that the video starts before all of it has arrived.
    encoder = subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error',
         '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', size,
         '-r', str(recording['frame_rate']), '-i', '-',
         '-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-threads', '2',
         '-pix_fmt', 'yuv420p', '-map_metadata', '-1', '-movflags', '+faststart',
         str(options.output)],
        stdin=subprocess.PIPE)
    still = options.output.with_suffix('.jpg')
    for index, picture in enumerate(pictures(options.recording, recording)):
        if index == 0:
            picture.save(still, quality=85, optimize=True)
        encoder.stdin.write(picture.tobytes())
    encoder.stdin.close()
    if encoder.wait() != 0:
        sys.exit('error: ffmpeg failed')
    for path in (options.output, still):
        print(f'{path}: {path.stat().st_size / 1000:.0f} kB')
        if path.stat().st_size > MAX_BYTES:
            sys.exit(f'error: {path} is larger than {MAX_BYTES / 1e6:.0f} MB')


if __name__ == '__main__':
    main()
