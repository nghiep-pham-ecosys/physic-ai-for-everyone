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

"""The true pose of pai_bot, straight from Gazebo. A real robot has nothing like this."""

import math

from gz.msgs10.pose_v_pb2 import Pose_V
from gz.transport13 import Node as GazeboNode
from pai_bringup.odometry import Pose

TOPIC = '/world/pai_world/dynamic_pose/info'


class TruePose:
    """Call a function with (simulation time, pose) for each pose of pai_bot in Gazebo."""

    def __init__(self, callback):
        """Subscribe. The callback runs in a thread of Gazebo, not in the ROS 2 executor."""
        self._callback = callback
        self._node = GazeboNode()
        if not self._node.subscribe(Pose_V, TOPIC, self._on_poses):
            raise RuntimeError(f'cannot subscribe to {TOPIC}')

    def _on_poses(self, msg):
        for item in msg.pose:
            if item.name == 'pai_bot':
                q = item.orientation
                yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y**2 + q.z**2))
                stamp = msg.header.stamp
                self._callback(
                    stamp.sec + stamp.nsec * 1e-9, Pose(item.position.x, item.position.y, yaw))
