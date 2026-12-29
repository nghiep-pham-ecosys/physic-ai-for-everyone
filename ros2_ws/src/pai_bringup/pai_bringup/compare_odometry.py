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

"""Compare one or more odometry topics with the true pose from Gazebo, over one drive."""

from bisect import bisect_left
from itertools import combinations
import math
import signal
import sys

from nav_msgs.msg import Odometry
from pai_basics.rigid2d import quaternion_to_yaw
from pai_bringup.odometry import between, difference, Pose, seen_from
from pai_bringup.true_pose import TruePose
from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

# The source of these numbers is the design note on the site: project/pai-bot-design.
GAP_S = 0.2     # s: between two true poses further apart than this, the truth is unknown
MOVED = 0.01    # m or rad: less than this counts as standing still
STILL_S = 1.0   # s of simulation time
LATE_S = 5.0    # s of simulation time to wait for the last messages of an odometry

DRIVER = 'drive_route'


def pose_at(track, time):
    """Return the pose at a time, from a list of (time, pose) in order of time."""
    index = bisect_left(track, time, key=lambda item: item[0])
    if index == 0 or index == len(track):
        raise ValueError(f'the track does not cover {time}')
    (t1, first), (t2, second) = track[index - 1], track[index]
    return between(first, second, (time - t1) / (t2 - t1))


def gaps(track):
    """Return (start, end) of each time without a pose that is longer than GAP_S."""
    return [(a[0], b[0]) for a, b in zip(track, track[1:]) if b[0] - a[0] > GAP_S]


def compare(truth, believed):
    """
    Return the last pose of a track and its errors against the truth.

    Both tracks are seen from where they start, because an odometry does not know where the
    robot stands in the world. Times in a gap of the truth are left out. The errors are
    (at the end, largest on the way), each as (meters, radians). A track that stops before
    the truth does is an error: nobody knows how far off it would be at the end.
    """
    early = truth[-1][0] - believed[-1][0]
    if early > GAP_S:
        raise ValueError(f'the track ends {early:.1f} s before the end of the truth')
    start = max(truth[0][0], believed[0][0])
    missing = gaps(truth)
    inside = [item for item in believed if start < item[0] < truth[-1][0]
              and not any(first < item[0] < last for first, last in missing)]
    if not inside:
        raise ValueError('the two tracks have no time in common')
    true_start, start_pose = pose_at(truth, inside[0][0]), inside[0][1]
    errors = [difference(seen_from(true_start, pose_at(truth, time)),
                         seen_from(start_pose, pose)) for time, pose in inside]
    largest = max(error[0] for error in errors), max(error[1] for error in errors)
    return seen_from(start_pose, inside[-1][1]), errors[-1], largest


class CompareOdometry(Node):
    """
    Record until the drive is over, then print the errors.

    Standing still is not enough: drive_route also stops the robot when it has no true pose,
    and goes on later. So the drive is over when the robot has moved, stands still, and no
    drive_route is running.
    """

    def __init__(self):
        """Listen to the topics of the parameter and to Gazebo."""
        super().__init__('compare_odometry')
        self.declare_parameter('topics', ['/diff_drive_controller/odom'], ParameterDescriptor(
            description='Topics with nav_msgs/msg/Odometry', read_only=True))
        self._tracks = {}
        for topic in self.get_parameter('topics').value:
            self._tracks[topic] = []
            self.create_subscription(
                Odometry, topic, lambda msg, topic=topic: self._on_odometry(topic, msg), 50)
        self._truth = []
        self._watching = self._moving = False
        self._rest = None  # (time, pose) since when the robot has not moved
        self._gazebo = TruePose(lambda time, pose: self._truth.append((time, pose)))
        self.create_timer(0.1, self._look)

    def _on_odometry(self, topic, msg):
        place, q, stamp = msg.pose.pose.position, msg.pose.pose.orientation, msg.header.stamp
        self._tracks[topic].append((
            stamp.sec + stamp.nanosec * 1e-9,
            Pose(place.x, place.y, quaternion_to_yaw(q.z, q.w))))

    def _look(self):
        if not self._watching:
            missing = [topic for topic, track in self._tracks.items() if not track]
            if missing or not self._truth:
                self.get_logger().info(
                    f'waiting for {", ".join(missing) or "the true pose"}',
                    throttle_duration_sec=5.0)
                return
            self._watching = True
            self._rest = self._truth[-1]
            self.get_logger().info('watching: drive now')
        time, pose = self._truth[-1]
        if max(difference(pose, self._rest[1])) > MOVED:
            self._moving = True
            self._rest = time, pose
            return
        still = time - self._rest[0]
        if not self._moving or still < STILL_S or DRIVER in self.get_node_names():
            return
        late = [topic for topic, track in self._tracks.items() if time - track[-1][0] > GAP_S]
        if late and still < LATE_S:
            return
        try:
            self._report(time)
        except ValueError as error:
            raise SystemExit(f'no complete comparison: {error} ({", ".join(late)})') from error
        raise SystemExit(0)

    def _report(self, time):
        truth = [item for item in self._truth if item[0] <= time]
        end = seen_from(truth[0][1], truth[-1][1])
        print(_line('truth', end), flush=True)
        for topic, track in self._tracks.items():
            pose, (away, turned), (most, most_turned) = compare(truth, track)
            print(f'{_line(topic, pose)}  off at the end: {away:.3f} m '
                  f'{math.degrees(turned):.1f} deg  at most: {most:.3f} m '
                  f'{math.degrees(most_turned):.1f} deg', flush=True)
        for first, last in gaps(truth):
            print(f'note: no true pose for {last - first:.1f} s, at {first:.1f} s', flush=True)
        # On a closed route, two different ways can end at the same place. So compare the
        # topics with each other too, over the whole drive.
        for (first, track), (second, other) in combinations(self._tracks.items(), 2):
            _, _, (apart, _) = compare(track, other)
            print(f'{first} and {second}: at most {apart:.3f} m apart', flush=True)


def _line(name, pose):
    return (f'{name:<28} x {pose.x:7.3f} m  y {pose.y:7.3f} m  '
            f'heading {math.degrees(pose.yaw):6.1f} deg')


def main():
    """Run the node until it has printed its report."""
    # See wheel_joint_publisher in pai_description: Ctrl+C can arrive twice.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    rclpy.init()
    try:
        rclpy.spin(CompareOdometry())
    except ExternalShutdownException:
        sys.exit('stopped before the drive was over')
    finally:
        rclpy.try_shutdown()
