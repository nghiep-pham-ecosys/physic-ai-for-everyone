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

import math
import os
import signal
import subprocess
import time
import xml.etree.ElementTree as ET

import pytest
import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import JointState
from std_msgs.msg import String
from tf2_msgs.msg import TFMessage
from urdf_checks import expand, PAI_BOT

# Own domains so that these tests cannot hear other ROS 2 nodes on the machine.
DOMAIN_ID = 64
RATE_TEST_DOMAIN_ID = 66
TIMEOUT_S = 30.0
# robot_description and tf_static are sent once and kept for late subscribers.
LATCHED = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)


def _spin_until(node, condition):
    deadline = time.monotonic() + TIMEOUT_S
    while not condition() and time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.1)
    return condition()


def _position(stamped):
    found = stamped.transform.translation
    return pytest.approx((found.x, found.y, found.z), abs=1e-9)


@pytest.fixture(scope='module')
def heard(tmp_path_factory):
    """Start the launch file, collect what it publishes, then stop it with Ctrl+C."""
    log = tmp_path_factory.mktemp('launch') / 'output.txt'
    with log.open('w') as output:
        launch = subprocess.Popen(
            ['ros2', 'launch', 'pai_description', 'description.launch.py'],
            env=dict(os.environ, ROS_DOMAIN_ID=str(DOMAIN_ID)),
            stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
    rclpy.init(domain_id=DOMAIN_ID)
    node = rclpy.create_node('test_client')
    data = {'descriptions': [], 'fixed': {}, 'moving': {}, 'joints': []}

    def keep(store):
        def callback(msg):
            for item in msg.transforms:
                store.setdefault(item.child_frame_id, []).append(item)
        return callback

    try:
        node.create_subscription(
            String, 'robot_description', lambda msg: data['descriptions'].append(msg.data),
            LATCHED)
        node.create_subscription(TFMessage, 'tf_static', keep(data['fixed']), LATCHED)
        node.create_subscription(TFMessage, 'tf', keep(data['moving']), 10)
        node.create_subscription(JointState, 'joint_states', data['joints'].append, 10)
        _spin_until(node, lambda: (
            data['descriptions'] and len(data['fixed']) >= 3 and len(data['joints']) >= 11
            and len(data['moving'].get('left_wheel_link', [])) >= 5))
    finally:
        node.destroy_node()
        rclpy.shutdown()
        os.killpg(launch.pid, signal.SIGINT)
        launch.wait(timeout=TIMEOUT_S)
    data['log'] = log.read_text()
    return data


def test_robot_description_is_the_expanded_file(heard):
    assert heard['descriptions'], heard['log']
    published = ET.canonicalize(heard['descriptions'][0], strip_text=True)
    assert published == ET.canonicalize(expand(PAI_BOT), strip_text=True)


def test_fixed_joints_are_on_tf_static(heard):
    assert set(heard['fixed']) == {'body_link', 'caster_link', 'sensor'}
    sensor = heard['fixed']['sensor'][0]
    assert sensor.header.frame_id == 'base_link'
    assert (0.10, 0.0, 0.10) == _position(sensor)
    assert sensor.transform.rotation.w == pytest.approx(1.0)


def test_wheels_turn_on_tf(heard):
    assert set(heard['moving']) == {'left_wheel_link', 'right_wheel_link'}
    wheel = heard['moving']['left_wheel_link']
    assert all((0.0, 0.14, 0.0) == _position(item) for item in wheel)
    # A turn about y: x and z stay zero, and y = sin(angle / 2) changes.
    turns = [item.transform.rotation for item in wheel]
    assert all(abs(turn.x) < 1e-9 and abs(turn.z) < 1e-9 for turn in turns)
    assert len({turn.y for turn in turns}) == len(turns)


def test_joint_states_follow_the_wheel_speed(heard):
    first, last = heard['joints'][0], heard['joints'][-1]
    assert list(first.name) == ['left_wheel_joint', 'right_wheel_joint']
    times = [msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9 for msg in (first, last)]
    elapsed = times[1] - times[0]
    # 1 rad/s by default, and about 10 messages per second.
    assert last.position[0] - first.position[0] == pytest.approx(elapsed, abs=1e-6)
    assert elapsed > 0.5 * (len(heard['joints']) - 1) / 10.0
    assert all(math.isfinite(angle) for msg in heard['joints'] for angle in msg.position)


def test_nothing_warns_and_everything_stops_cleanly(heard):
    log = heard['log']
    for word in ['Traceback', '[WARN]', '[ERROR]', 'process has died']:
        assert word not in log, log
    assert log.count('process has finished cleanly') == 2, log


@pytest.mark.parametrize('rate', ['0.0', '1000.0'])
def test_a_rate_outside_the_limits_stops_the_node(rate):
    result = subprocess.run(
        ['ros2', 'run', 'pai_description', 'wheel_joint_publisher',
         '--ros-args', '-p', f'rate_hz:={rate}'],
        env=dict(os.environ, ROS_DOMAIN_ID=str(RATE_TEST_DOMAIN_ID)),
        capture_output=True, text=True, timeout=TIMEOUT_S)
    assert result.returncode != 0
    assert 'rate_hz' in result.stderr
