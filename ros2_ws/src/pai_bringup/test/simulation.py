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

"""Helper for the tests: start the simulation, command the robot, record where it is."""

from collections import namedtuple
import math
import os
import signal
import subprocess
import time

from controller_manager_msgs.srv import ListControllers
from geometry_msgs.msg import TwistStamped
from gz.msgs10.pose_v_pb2 import Pose_V
from gz.transport13 import Node as GazeboNode
from nav_msgs.msg import Odometry
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import JointState

CONTROLLERS = ['diff_drive_controller', 'joint_state_broadcaster']
COMMAND_TOPIC = '/diff_drive_controller/cmd_vel'
# Seconds on the clock on the wall, for every wait. A slow machine needs more than a fast one.
TIMEOUT_S = 90.0
STOP_TIMEOUT_S = 30.0

Pose = namedtuple('Pose', 'time x y z roll pitch yaw')


def _pose(msg, stamp):
    """Turn a Gazebo or ROS pose into numbers; angles in radians."""
    p, q = msg.position, msg.orientation
    return Pose(
        stamp, p.x, p.y, p.z,
        math.atan2(2 * (q.w * q.x + q.y * q.z), 1 - 2 * (q.x**2 + q.y**2)),
        math.asin(max(-1.0, min(1.0, 2 * (q.w * q.y - q.z * q.x)))),
        math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y**2 + q.z**2)))


def _seconds(stamp):
    return stamp.sec + getattr(stamp, 'nsec', getattr(stamp, 'nanosec', 0)) * 1e-9


class Simulation:
    """One running launch file and everything heard from it."""

    def __init__(self, domain_id, log_path, *launch_arguments, launch_file='sim.launch.py'):
        """Start the launch file in its own process group and listen to it."""
        self._log_path = log_path
        partition = f'pai_test_{domain_id}_{os.getpid()}'
        with log_path.open('w') as output:
            self._launch = subprocess.Popen(
                ['ros2', 'launch', 'pai_bringup', launch_file, *launch_arguments],
                env=dict(os.environ, ROS_DOMAIN_ID=str(domain_id), GZ_PARTITION=partition),
                stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
        self.now = None      # simulation time
        self.truth = []      # where Gazebo says the robot is
        self.links = {}      # the same for each link, inside the robot
        self.odometry = []   # where the controller believes it is
        self.joints = []
        self.command = None  # (forward, turn), sent 20 times per second; None sends nothing

        self._context = rclpy.Context()
        self._context.init(domain_id=domain_id)
        self.node = rclpy.create_node('test_client', context=self._context)
        self._executor = rclpy.executors.SingleThreadedExecutor(context=self._context)
        self._executor.add_node(self.node)
        self.node.create_subscription(Clock, '/clock', self._on_clock, qos_profile_sensor_data)
        self.node.create_subscription(JointState, '/joint_states', self.joints.append, 10)
        self.node.create_subscription(
            Odometry, '/diff_drive_controller/odom', self._on_odometry, 10)
        self._publisher = self.node.create_publisher(TwistStamped, COMMAND_TOPIC, 10)
        self._list = self.node.create_client(
            ListControllers, '/controller_manager/list_controllers')
        self.node.create_timer(0.05, self._send)

        # The partition keeps other Gazebo programs on this machine out.
        os.environ['GZ_PARTITION'] = partition
        self._gazebo = GazeboNode()
        self._gazebo.subscribe(Pose_V, '/world/pai_world/dynamic_pose/info', self._on_poses)

    def _on_clock(self, msg):
        self.now = _seconds(msg.clock)

    def _on_odometry(self, msg):
        self.odometry.append(_pose(msg.pose.pose, _seconds(msg.header.stamp)))

    def _on_poses(self, msg):
        stamp = _seconds(msg.header.stamp)
        for item in msg.pose:
            if item.name == 'pai_bot':
                self.truth.append(_pose(item, stamp))
            else:
                self.links.setdefault(item.name, []).append(_pose(item, stamp))

    def _send(self):
        if self.command is None or self.now is None:
            return
        msg = TwistStamped()
        msg.header.stamp.sec = int(self.now)
        msg.header.stamp.nanosec = int(self.now % 1 * 1e9)
        msg.header.frame_id = 'base_link'
        msg.twist.linear.x, msg.twist.angular.z = (float(value) for value in self.command)
        self._publisher.publish(msg)

    def log(self):
        """Return what the launch file and its programs printed."""
        return self._log_path.read_text()

    def wait(self, condition, what, limit=TIMEOUT_S):
        """Wait until the condition holds; fail with a clear message if it takes too long."""
        deadline = time.monotonic() + limit
        while not condition():
            running = self._launch.poll() is None
            assert running, f'the launch file stopped before: {what}\n{self.log()}'
            waiting = time.monotonic() < deadline
            assert waiting, f'{limit:.0f} s passed without: {what}\n{self.log()}'
            self._executor.spin_once(timeout_sec=0.05)

    def run_for(self, seconds):
        """Let the given simulation time pass."""
        end = self.now + seconds
        self.wait(lambda: self.now >= end, f'{seconds} s of simulation time')

    def active_controllers(self):
        """Ask the controller manager which controllers are active."""
        self.wait(self._list.service_is_ready, 'a controller manager')
        future = self._list.call_async(ListControllers.Request())
        self.wait(future.done, 'an answer from the controller manager')
        return sorted(c.name for c in future.result().controller if c.state == 'active')

    def wait_until_ready(self):
        """Wait for the clock, the robot and both controllers."""
        self.wait(lambda: self.now is not None, 'simulation time on /clock')
        self.wait(lambda: self.truth, 'pai_bot in the world')
        self.wait(lambda: self.active_controllers() == CONTROLLERS, 'both controllers active')
        self.wait(lambda: self.odometry and self.joints, 'odometry and joint states')

    def drive(self, forward, turn, seconds):
        """Send one command for some simulation time, then stop. Return the true poses."""
        first = len(self.truth) - 1
        self.command = (forward, turn)
        self.run_for(seconds)
        self.command = (0.0, 0.0)
        self.run_for(1.5)
        self.command = None
        return self.truth[first:]

    def processes(self):
        """List the programs of the launch file that still run."""
        found = subprocess.run(
            ['pgrep', '-a', '-g', str(self._launch.pid)], capture_output=True, text=True)
        return found.stdout.splitlines()

    def stop(self):
        """
        Stop like Ctrl+C. Return the programs that are left, after killing them.

        The Gazebo server does not always react to Ctrl+C. The launch file then waits 15 s
        and kills it, so this must wait longer than that.
        """
        self.node.destroy_node()
        self._executor.shutdown()
        self._context.try_shutdown()
        try:
            self._launch.send_signal(signal.SIGINT)
            self._launch.wait(timeout=STOP_TIMEOUT_S)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            pass
        left = self.processes()
        if left:
            os.killpg(self._launch.pid, signal.SIGKILL)
        self._launch.wait(timeout=STOP_TIMEOUT_S)
        return left
