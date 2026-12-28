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

"""Node that publishes the angles of the two wheel joints at a fixed rate."""

import signal

from rcl_interfaces.msg import FloatingPointRange, ParameterDescriptor
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import JointState

# These names must match the joints in urdf/pai_bot.urdf.xacro.
WHEEL_JOINTS = ['left_wheel_joint', 'right_wheel_joint']


class WheelJointPublisher(Node):
    """Turn both wheels at a constant speed, in place of real wheel encoders."""

    def __init__(self):
        """Read the parameters and start the publishing timer."""
        super().__init__('wheel_joint_publisher')
        # Read once, so read-only. A rate outside the range stops the node at startup.
        rate_limits = ParameterDescriptor(
            description='Messages per second',
            read_only=True,
            floating_point_range=[FloatingPointRange(from_value=1.0, to_value=50.0)])
        self.declare_parameter('rate_hz', 10.0, rate_limits)
        self.declare_parameter(
            'wheel_speed', 1.0, ParameterDescriptor(description='rad/s', read_only=True))
        self._speed = self.get_parameter('wheel_speed').value
        self._publisher = self.create_publisher(JointState, 'joint_states', 10)
        self._start = self.get_clock().now()
        self.create_timer(1.0 / self.get_parameter('rate_hz').value, self._publish)

    def _publish(self):
        now = self.get_clock().now()
        angle = self._speed * (now - self._start).nanoseconds * 1e-9

        msg = JointState()
        msg.header.stamp = now.to_msg()
        msg.name = WHEEL_JOINTS
        msg.position = [angle, angle]
        msg.velocity = [self._speed, self._speed]
        self._publisher.publish(msg)


def main():
    """Run the node until Ctrl+C."""
    # Ctrl+C can arrive twice: from the terminal and from ros2 launch. Without this line,
    # the second one would interrupt the cleanup. rclpy still sees it and ends the spin.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    rclpy.init()
    node = WheelJointPublisher()
    try:
        rclpy.spin(node)
    except ExternalShutdownException:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
