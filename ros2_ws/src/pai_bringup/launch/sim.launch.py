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

"""Start Gazebo without a window, put pai_bot in the world and start its controllers."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction, RegisterEventHandler, Shutdown
from launch.event_handlers import OnProcessExit
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from pai_bringup.wheels import wheel_size
import xacro


def start_simulation(context):
    """Expand the description first, because the wheel size comes from it."""
    urdf = xacro.process_file(LaunchConfiguration('model').perform(context)).toxml()
    radius, separation = wheel_size(urdf)

    # The server only: physics and no window. If it stops, everything stops.
    gazebo = Node(
        package='ros_gz_sim', executable='gzserver', output='screen',
        parameters=[{'world_sdf_file': LaunchConfiguration('world'), 'verbosity_level': 2}],
        on_exit=Shutdown(reason='Gazebo stopped'))
    # [ means one way only, from Gazebo to ROS 2.
    clock_bridge = Node(
        package='ros_gz_bridge', executable='parameter_bridge', output='screen',
        arguments=['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'])
    state_publisher = Node(
        package='robot_state_publisher', executable='robot_state_publisher', output='screen',
        parameters=[{'robot_description': urdf, 'use_sim_time': True}])
    # base_link is on the wheel axis, so it starts one wheel radius above the ground.
    spawn_robot = Node(
        package='ros_gz_sim', executable='create', output='screen',
        parameters=[{'topic': 'robot_description', 'name': 'pai_bot', 'z': radius}])
    controllers = Node(
        package='controller_manager', executable='spawner', output='screen',
        arguments=[
            'joint_state_broadcaster', 'diff_drive_controller',
            '--controller-manager-timeout', '30',
            # Preparing to draw the scene for a lidar pauses the simulation for some seconds,
            # and a controller can only start in a running simulation.
            '--switch-timeout', '30', '--service-call-timeout', '35',
            f'--controller-ros-args=-p wheel_radius:={radius}',
            f'--controller-ros-args=-p wheel_separation:={separation}'])
    return [
        gazebo, clock_bridge, state_publisher, spawn_robot,
        # The controller manager lives in the robot, so it exists only after the robot does.
        RegisterEventHandler(OnProcessExit(target_action=spawn_robot, on_exit=[controllers])),
    ]


def generate_launch_description():
    """Describe the launch arguments; the rest needs their values."""
    share = FindPackageShare('pai_bringup')
    return LaunchDescription([
        DeclareLaunchArgument(
            'world', default_value=PathJoinSubstitution([share, 'worlds', 'pai_world.sdf']),
            description='Path of the world file'),
        DeclareLaunchArgument(
            'model', default_value=PathJoinSubstitution([share, 'urdf', 'pai_bot_sim.urdf.xacro']),
            description='Path of the robot description'),
        OpaqueFunction(function=start_simulation),
    ])
