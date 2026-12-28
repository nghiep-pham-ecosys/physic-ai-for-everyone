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

"""Exercise 2 of lesson 04: drive a given distance, measured in simulation time."""

import signal
import sys

from geometry_msgs.msg import TwistStamped
from pai_bringup.straight_drive import plan_drive
from rcl_interfaces.msg import FloatingPointRange, ParameterDescriptor
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter

# These two must match config/controllers.yaml.
MAX_SPEED = 0.5  # m/s
MAX_ACCEL = 1.0  # m/s^2


class DriveDistance(Node):
    """Send one speed for the planned time, then zero until the robot stands still."""

    def __init__(self):
        """Plan the drive and start a timer that follows simulation time."""
        super().__init__(
            'drive_distance',
            parameter_overrides=[Parameter('use_sim_time', value=True)])
        self.declare_parameter('distance', 1.0, ParameterDescriptor(
            description='Meters; negative is reverse', read_only=True))
        self.declare_parameter('speed', 0.3, ParameterDescriptor(
            description='m/s', read_only=True,
            floating_point_range=[FloatingPointRange(from_value=0.05, to_value=MAX_SPEED)]))
        distance = self.get_parameter('distance').value
        self._speed, self._duration = plan_drive(
            distance, self.get_parameter('speed').value, MAX_ACCEL)
        self._publisher = self.create_publisher(
            TwistStamped, 'diff_drive_controller/cmd_vel', 10)
        self._start = None
        # This timer runs on the node's clock. Without /clock it never fires.
        self.create_timer(0.02, self._step)
        self.get_logger().info(
            f'{distance} m: {self._speed:.3f} m/s for {self._duration:.3f} s of simulation time')

    def _step(self):
        if self._publisher.get_subscription_count() == 0:
            return
        now = self.get_clock().now()
        if self._start is None:
            self._start = now
        elapsed = (now - self._start).nanoseconds * 1e-9

        msg = TwistStamped()
        msg.header.stamp = now.to_msg()
        msg.twist.linear.x = self._speed if elapsed < self._duration else 0.0
        self._publisher.publish(msg)
        # Braking takes as long as speeding up; half a second more is a margin.
        if elapsed > self._duration + abs(self._speed) / MAX_ACCEL + 0.5:
            self.get_logger().info('done')
            raise SystemExit(0)


def main():
    """Run the node until the drive is over."""
    # See wheel_joint_publisher in pai_description: Ctrl+C can arrive twice.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    rclpy.init()
    try:
        node = DriveDistance()
        rclpy.spin(node)
    except ExternalShutdownException:
        sys.exit('stopped before the drive was over')
    finally:
        rclpy.try_shutdown()
