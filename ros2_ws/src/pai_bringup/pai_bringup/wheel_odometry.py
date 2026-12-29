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

"""Compute the pose of the robot from the angles of its wheels."""

import signal

from nav_msgs.msg import Odometry
from pai_basics.rigid2d import yaw_to_quaternion
from pai_bringup.odometry import advance, Pose
from pai_bringup.wheels import wheel_size
from rcl_interfaces.msg import FloatingPointRange, ParameterDescriptor
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import JointState
from std_msgs.msg import String


class WheelOdometry(Node):
    """Add up the way of both wheels. The pose starts at zero with the first wheel angles."""

    def __init__(self):
        """Wait for the robot description first, because the wheel size comes from it."""
        super().__init__('wheel_odometry')
        self.declare_parameter('separation_factor', 1.0, ParameterDescriptor(
            description='Multiplies the wheel separation of the robot description',
            read_only=True,
            floating_point_range=[FloatingPointRange(from_value=0.5, to_value=2.0)]))
        self._factor = self.get_parameter('separation_factor').value
        self._wheels = None  # radius and separation
        self._angles = None  # left and right, of the last message
        self._pose = Pose(0.0, 0.0, 0.0)
        self._publisher = self.create_publisher(Odometry, '~/odom', 10)
        # The description was sent once, long ago. Transient local asks for that old message.
        self.create_subscription(
            String, 'robot_description', self._on_description,
            QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_subscription(JointState, 'joint_states', self._on_joints, 10)

    def _on_description(self, msg):
        radius, separation = wheel_size(msg.data)
        self._wheels = radius, separation * self._factor
        self.get_logger().info(
            f'wheel radius {radius:.3f} m, wheel separation {separation:.3f} m '
            f'times {self._factor}')

    def _on_joints(self, msg):
        if self._wheels is None:
            return
        radius, separation = self._wheels
        # The order of the joints in the message is not fixed, so look them up by name.
        angles = [msg.position[msg.name.index(f'{side}_wheel_joint')]
                  for side in ('left', 'right')]
        if self._angles is not None:
            left, right = (
                (new - old) * radius for new, old in zip(angles, self._angles))
            self._pose = advance(self._pose, left, right, separation)
        self._angles = angles

        odom = Odometry()
        odom.header.stamp = msg.header.stamp
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_link'
        odom.pose.pose.position.x = self._pose.x
        odom.pose.pose.position.y = self._pose.y
        q = odom.pose.pose.orientation
        q.z, q.w = yaw_to_quaternion(self._pose.yaw)
        # Pose only: this node fills in no speed and no covariance. It also sends no
        # transform, because the controller already publishes odom -> base_link.
        self._publisher.publish(odom)


def main():
    """Run the node until Ctrl+C."""
    # See wheel_joint_publisher in pai_description: Ctrl+C can arrive twice.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    rclpy.init()
    try:
        rclpy.spin(WheelOdometry())
    except ExternalShutdownException:
        pass
    finally:
        rclpy.try_shutdown()
