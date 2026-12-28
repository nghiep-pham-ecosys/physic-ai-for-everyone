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

"""Start the simulation of lesson 04 with an IMU and a 2D lidar on pai_bot."""

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, IncludeLaunchDescription, UnsetEnvironmentVariable)
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    """Describe the simulation and the bridge for the two sensor topics."""
    share = FindPackageShare('pai_bringup')
    return LaunchDescription([
        DeclareLaunchArgument(
            'model',
            default_value=PathJoinSubstitution([share, 'urdf', 'pai_bot_sensors.urdf.xacro']),
            description='Path of the robot description'),
        # Gazebo draws the scene for the lidar. Without a display it does so in memory.
        UnsetEnvironmentVariable('DISPLAY'),
        IncludeLaunchDescription(
            PathJoinSubstitution([share, 'launch', 'sim.launch.py']),
            launch_arguments={'model': LaunchConfiguration('model')}.items()),
        Node(
            package='ros_gz_bridge', executable='parameter_bridge', name='sensor_bridge',
            output='screen',
            arguments=[
                '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
                '/imu/data_raw@sensor_msgs/msg/Imu[gz.msgs.IMU']),
    ])
