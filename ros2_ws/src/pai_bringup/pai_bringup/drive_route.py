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

"""Drive pai_bot once around the route of lesson 06, steered by the true pose."""

import signal
import sys

from geometry_msgs.msg import TwistStamped
from pai_bringup.odometry import seen_from
from pai_bringup.route import follow, OTHER_DIRECTION, ROUTE, STALE
from pai_bringup.true_pose import TruePose
from rcl_interfaces.msg import ParameterDescriptor
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter


class DriveRoute(Node):
    """
    Follow the route, then stop.

    The odometry is what we test, so it must not steer. With the true pose, every run takes
    the same way, and a wrong odometry cannot lead the robot into an obstacle.
    """

    def __init__(self):
        """Prepare the route and start a timer that follows simulation time."""
        super().__init__(
            'drive_route', parameter_overrides=[Parameter('use_sim_time', value=True)])
        self.declare_parameter('other_direction', False, ParameterDescriptor(
            description='Drive the route the other way round', read_only=True))
        turned_round = self.get_parameter('other_direction').value
        self._driver = follow(OTHER_DIRECTION if turned_round else ROUTE)
        next(self._driver)
        self._start = None
        self._seen = None  # (simulation time, pose), the newest from Gazebo
        self._publisher = self.create_publisher(
            TwistStamped, 'diff_drive_controller/cmd_vel', 10)
        self._truth = TruePose(self._on_pose)
        # This timer runs on the node's clock. Without /clock it never fires.
        self.create_timer(0.02, self._step)

    def _on_pose(self, time, pose):
        self._seen = time, pose

    def _step(self):
        if self._seen is None or self._publisher.get_subscription_count() == 0:
            return
        (seen_at, pose), now = self._seen, self.get_clock().now()
        if self._start is None:
            self._start = pose
            self.get_logger().info('driving')
        msg = TwistStamped()
        msg.header.stamp = now.to_msg()
        if now.nanoseconds * 1e-9 - seen_at > STALE:
            # With an old pose the robot would drive past the next corner. Stop and wait.
            self._publisher.publish(msg)
            self.get_logger().warning(
                'no true pose from Gazebo: waiting', throttle_duration_sec=1.0)
            return
        try:
            msg.twist.linear.x, msg.twist.angular.z = self._driver.send(
                seen_from(self._start, pose))
        except StopIteration:
            self._publisher.publish(msg)  # zero: stop
            self.get_logger().info('back at the start')
            raise SystemExit(0) from None
        self._publisher.publish(msg)


def main():
    """Run the node until the robot is back."""
    # See wheel_joint_publisher in pai_description: Ctrl+C can arrive twice.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    rclpy.init()
    try:
        rclpy.spin(DriveRoute())
    except ExternalShutdownException:
        sys.exit('stopped before the drive was over')
    finally:
        rclpy.try_shutdown()
