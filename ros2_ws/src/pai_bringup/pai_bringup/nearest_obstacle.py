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

"""Node that turns each laser scan into one point: the nearest obstacle."""

import math
import signal

from geometry_msgs.msg import PointStamped
from pai_bringup.scan import nearest, to_point
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


class NearestObstacle(Node):
    """Publish the nearest obstacle of each scan, and log it once per second."""

    def __init__(self):
        """Subscribe to the scans with the quality of service for sensor data."""
        super().__init__('nearest_obstacle')
        self._publisher = self.create_publisher(PointStamped, 'nearest_obstacle', 10)
        self.create_subscription(LaserScan, 'scan', self._on_scan, qos_profile_sensor_data)

    def _on_scan(self, scan):
        found = nearest(
            scan.ranges, scan.angle_min, scan.angle_increment, scan.range_min, scan.range_max)
        if found is None:
            self.get_logger().info('nothing in range', throttle_duration_sec=1.0)
            return
        distance, angle = found
        point = PointStamped()
        # Same time and same frame as the scan: the point says when and from where it was seen.
        point.header = scan.header
        point.point.x, point.point.y = to_point(distance, angle)
        self._publisher.publish(point)
        self.get_logger().info(
            f'{distance:.2f} m at {math.degrees(angle):.0f} degrees', throttle_duration_sec=1.0)


def main():
    """Run the node until Ctrl+C."""
    # See wheel_joint_publisher in pai_description: Ctrl+C can arrive twice.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    rclpy.init()
    try:
        rclpy.spin(NearestObstacle())
    except ExternalShutdownException:
        pass
    finally:
        rclpy.try_shutdown()
