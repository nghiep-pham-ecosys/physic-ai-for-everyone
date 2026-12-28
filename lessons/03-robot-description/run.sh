#!/usr/bin/env bash
# Lesson 03 demo: expand the robot description, publish it, then inspect its frames.
# Fails if any step fails. Needs no GUI.
set -eo pipefail

export ROS_DOMAIN_ID=65
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/setup.bash

fail() {
    echo "FAIL: lesson 03: $1" >&2
    exit 1
}

echo "--- 1/4 expand the xacro file"
model="$(ros2 pkg prefix --share pai_description)/urdf/pai_bot.urdf.xacro"
urdf=$(xacro "$model") || fail "xacro cannot expand $model"
echo "links: $(grep -c '<link ' <<<"$urdf"), joints: $(grep -c '<joint ' <<<"$urdf")"

work=$(mktemp -d)
setsid ros2 launch pai_description description.launch.py >"$work/launch.log" 2>&1 &
launch_pid=$!
cleanup() {
    kill -INT -- "-$launch_pid" 2>/dev/null || true
    wait "$launch_pid" 2>/dev/null || true
    rm -rf "$work"
}
trap cleanup EXIT

echo "--- 2/4 tree"
missing="every frame"
# view_frames listens for a few seconds. Try again if the nodes were slow to start.
for _ in 1 2 3; do
    tree=$(cd "$work" && timeout 30 ros2 run tf2_tools view_frames 2>&1) || true
    tree=${tree//\\n/ }  # the answer is one line, with \n written out between the frames
    missing=""
    for frame in base_link body_link left_wheel_link right_wheel_link caster_link sensor; do
        grep -qw "$frame" <<<"$tree" || missing="$missing $frame"
    done
    if [ -z "$missing" ]; then break; fi
done
if [ -n "$missing" ]; then
    cat "$work/launch.log" >&2
    fail "missing in the tree: $missing"
fi
echo "found base_link body_link left_wheel_link right_wheel_link caster_link sensor"

echo "--- 3/4 fixed transform base_link -> sensor"
fixed=$(timeout 6 stdbuf -oL ros2 run tf2_ros tf2_echo base_link sensor 2>&1 || true)
grep -m1 'Translation' <<<"$fixed" || fail "no transform base_link -> sensor"
grep -q 'Translation: \[0.100, 0.000, 0.100\]' <<<"$fixed" \
    || fail "the sensor is not at 0.100, 0.000, 0.100"

echo "--- 4/4 moving transform base_link -> left_wheel_link"
wheel=$(timeout 6 stdbuf -oL ros2 run tf2_ros tf2_echo base_link left_wheel_link 2>&1 || true)
grep -m1 'Translation' <<<"$wheel" || fail "no transform base_link -> left_wheel_link"
grep -q 'Translation: \[0.000, 0.140, 0.000\]' <<<"$wheel" \
    || fail "the left wheel is not at 0.000, 0.140, 0.000"
turns=$(grep 'in Quaternion' <<<"$wheel" || true)
head -3 <<<"$turns"
[ "$(sort -u <<<"$turns" | wc -l)" -ge 2 ] || fail "the left wheel does not turn"

echo "PASS: lesson 03"
