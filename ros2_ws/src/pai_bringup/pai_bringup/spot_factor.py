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

"""Exercise 2 of lesson 06: find the separation factor from turns on the spot."""

import math
import signal
import sys

from geometry_msgs.msg import TwistStamped
from pai_bringup.route import STALE
from pai_bringup.true_pose import TruePose
from pai_bringup.wheels import wheel_size
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import JointState
from std_msgs.msg import String

# The source of these numbers is the design note on the site: project/pai-bot-design.
TURN_RATE = 1.0    # rad/s
TURN = math.tau    # rad, one full turn to each side
SETTLE_S = 1.0     # s of simulation time to come to rest


def factor(wheel_way, separation, true_turn):
    """Return the factor for the separation with which the wheels report the true turn."""
    if abs(true_turn) < 1.0:
        raise ValueError(f'a turn of {true_turn:.2f} rad is too small to measure a factor')
    return wheel_way / separation / true_turn


class SpotFactor(Node):
    """Turn once to the left and once to the right, and compare the wheels with the truth."""

    def __init__(self):
        """Listen to the wheels, the robot description and Gazebo."""
        super().__init__(
            'spot_factor', parameter_overrides=[Parameter('use_sim_time', value=True)])
        self._wheels = self._way = self._last = None
        self._seen_at = 0.0  # simulation time of the newest true pose
        self._turned = 0.0  # adds up over full turns, unlike a yaw between -pi and pi
        self._sides = [1.0, -1.0]
        self._start = self._stopped = None
        self._publisher = self.create_publisher(
            TwistStamped, 'diff_drive_controller/cmd_vel', 10)
        self.create_subscription(
            String, 'robot_description', self._on_description,
            QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_subscription(JointState, 'joint_states', self._on_joints, 10)
        self._truth = TruePose(self._on_pose)
        self.create_timer(0.02, self._step)

    def _on_description(self, msg):
        self._wheels = wheel_size(msg.data)

    def _on_joints(self, msg):
        """Keep how much further the right wheel has rolled than the left one, in radians."""
        self._way = (msg.position[msg.name.index('right_wheel_joint')]
                     - msg.position[msg.name.index('left_wheel_joint')])

    def _on_pose(self, time, pose):
        if self._last is not None:
            self._turned += math.remainder(pose.yaw - self._last, math.tau)
        self._seen_at = time  # first: _step runs in another thread and starts when _last is set
        self._last = pose.yaw

    def _step(self):
        if None in (self._wheels, self._way, self._last):
            return
        now = self.get_clock().now()
        age = now.nanoseconds * 1e-9 - self._seen_at
        if age > STALE:
            # Part of the turn would be missing, and the factor would be wrong.
            stop = TwistStamped()
            stop.header.stamp = now.to_msg()
            self._publisher.publish(stop)
            raise SystemExit(f'no true pose from Gazebo for {age:.1f} s: start again')
        if self._start is None:
            self._start = self._way, self._turned
        way, turned = self._way - self._start[0], self._turned - self._start[1]
        msg = TwistStamped()
        msg.header.stamp = now.to_msg()
        if self._stopped is None and abs(turned) < TURN:
            msg.twist.angular.z = TURN_RATE * self._sides[0]
        elif self._stopped is None:
            self._stopped = now
        elif (now - self._stopped).nanoseconds * 1e-9 > SETTLE_S:
            radius, separation = self._wheels
            print(f'turned {math.degrees(turned):.0f} degrees: '
                  f'factor {factor(way * radius, separation, turned):.3f}', flush=True)
            self._start = self._stopped = None
            self._sides.pop(0)
        self._publisher.publish(msg)
        if not self._sides:
            raise SystemExit(0)


def main():
    """Run the node until both turns are done."""
    # See wheel_joint_publisher in pai_description: Ctrl+C can arrive twice.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    rclpy.init()
    try:
        rclpy.spin(SpotFactor())
    except ExternalShutdownException:
        sys.exit('stopped before the turns were over')
    finally:
        rclpy.try_shutdown()
