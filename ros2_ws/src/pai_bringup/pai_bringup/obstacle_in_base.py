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

"""Exercise 2 of lesson 05: the nearest obstacle, seen from base_link."""

import signal

from geometry_msgs.msg import PointStamped
from pai_basics.rigid2d import apply, quaternion_to_yaw, transform
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformException, TransformListener


class ObstacleInBase(Node):
    """Convert each point of nearest_obstacle from the frame in its header to base_link."""

    def __init__(self):
        """Listen to the transforms and to the points."""
        super().__init__('obstacle_in_base')
        self._buffer = Buffer()
        self._listener = TransformListener(self._buffer, self)
        self._publisher = self.create_publisher(PointStamped, 'obstacle_in_base', 10)
        self.create_subscription(PointStamped, 'nearest_obstacle', self._on_point, 10)

    def _on_point(self, seen):
        try:
            # The lidar is fixed to the robot, so the transform is the same at any time.
            found = self._buffer.lookup_transform(
                'base_link', seen.header.frame_id, Time()).transform
        except TransformException as error:
            self.get_logger().warning(f'No transform yet: {error}', throttle_duration_sec=1.0)
            return
        # The lidar is level, so a transform in the plane is enough.
        base_from_lidar = transform(
            found.translation.x, found.translation.y,
            quaternion_to_yaw(found.rotation.z, found.rotation.w))
        point = PointStamped()
        point.header.stamp = seen.header.stamp
        point.header.frame_id = 'base_link'
        point.point.x, point.point.y = apply(base_from_lidar, (seen.point.x, seen.point.y))
        point.point.z = seen.point.z + found.translation.z
        self._publisher.publish(point)
        self.get_logger().info(
            f'x={point.point.x:.2f} y={point.point.y:.2f} in base_link',
            throttle_duration_sec=1.0)


def main():
    """Run the node until Ctrl+C."""
    # See wheel_joint_publisher in pai_description: Ctrl+C can arrive twice.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    rclpy.init()
    try:
        rclpy.spin(ObstacleInBase())
    except ExternalShutdownException:
        pass
    finally:
        rclpy.try_shutdown()
