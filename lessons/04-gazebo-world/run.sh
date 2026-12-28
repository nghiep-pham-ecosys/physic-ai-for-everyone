#!/usr/bin/env bash
# Lesson 04 demo: start Gazebo without a GUI, put pai_bot in the world and drive it forward.
# Fails if any step fails. Every wait has a time limit. Leaves no Gazebo process behind.
set -eo pipefail

export ROS_DOMAIN_ID=67
export GZ_PARTITION="pai_lesson_04_$$"  # keeps other Gazebo programs on this machine out
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/setup.bash

command_topic=/diff_drive_controller/cmd_vel
work=$(mktemp -d)

fail() {
    echo "FAIL: lesson 04: $1" >&2
    echo "warnings and errors in the output of the launch file:" >&2
    grep -E '\[(WARN|ERROR)\]|\[Err\]|terminate called' "$work/launch.log" \
        | cut -c1-300 | head -n 20 >&2 || true
    echo "its last lines:" >&2
    grep -v 'Created service' "$work/launch.log" | cut -c1-300 | tail -n 10 >&2 || true
    exit 1
}

# setsid gives the launch file and all its programs one process group of their own.
# Programs that a script starts with & ignore Ctrl+C; env turns it on again.
setsid env --default-signal=INT ros2 launch pai_bringup sim.launch.py >"$work/launch.log" 2>&1 &
launch_pid=$!
command_pid=""

# Stop like Ctrl+C. The Gazebo server does not always react; the launch file then kills it
# after 15 s. Whatever still runs after 30 s is killed here, and makes stop_all fail.
stop_all() {
    if [ -n "$command_pid" ]; then kill -INT -- "-$command_pid" 2>/dev/null || true; fi
    kill -INT "$launch_pid" 2>/dev/null || true
    for _ in $(seq 60); do
        pgrep -g "$launch_pid" >/dev/null || return 0
        sleep 0.5
    done
    pgrep -a -g "$launch_pid" >&2 || true
    kill -KILL -- "-$launch_pid" 2>/dev/null || true
    return 1
}
cleanup() {
    stop_all || true
    rm -rf "$work"
}
trap cleanup EXIT

# Repeat a check until it passes. Fail when the launch file stops or the time is over.
detail=""
wait_for() {  # seconds, message, check
    local end=$((SECONDS + $1))
    until "$3"; do
        kill -0 "$launch_pid" 2>/dev/null || fail "$2 (the launch file stopped)"
        [ "$SECONDS" -lt "$end" ] || fail "$2 (waited $1 s)${detail:+: $detail}"
        sleep 0.5
    done
    detail=""
}

# Where Gazebo says the robot is, in meters along x and y.
position() {
    timeout -k 5 15 gz model -m pai_bot -p 2>/dev/null \
        | grep -m1 -oE '\[-?[0-9.]+ -?[0-9.]+ -?[0-9.]+\]' | tr -d '[]' | cut -d' ' -f1,2
}

echo "--- 1/5 simulation time"
clock_runs() {
    clock=$(timeout -k 5 15 ros2 topic echo --once /clock rosgraph_msgs/msg/Clock 2>/dev/null)
}
wait_for 60 "no simulation time on /clock" clock_runs
echo "/clock: $(awk '/ sec:/ {s=$2} /nanosec:/ {n=$2} END {printf "%.3f s", s + n / 1e9}' <<<"$clock")"

echo "--- 2/5 the robot is in the world"
robot_is_there() { start=$(position); }
wait_for 60 "pai_bot is not in the world" robot_is_there
echo "pai_bot stands at x y = $start"

echo "--- 3/5 controllers"
both_active() {
    local list
    list=$(timeout -k 5 15 ros2 control list_controllers 2>/dev/null) || list=""
    detail=$(awk '{print $1, $3}' <<<"$list" | paste -sd ',')
    if [ -z "$list" ]; then detail="there is no controller manager"; fi
    [ "$(grep -cE '^(joint_state_broadcaster|diff_drive_controller) .* active' <<<"$list")" -eq 2 ]
}
wait_for 60 "the two controllers are not active" both_active
echo "joint_state_broadcaster and diff_drive_controller are active"

echo "--- 4/5 drive forward at 0.3 m/s"
setsid env --default-signal=INT timeout -k 5 90 ros2 topic pub --rate 10 "$command_topic" \
    geometry_msgs/msg/TwistStamped '{twist: {linear: {x: 0.3}}}' >"$work/command.log" 2>&1 &
command_pid=$!
moved_half_a_meter() {
    now=$(position) || return 1
    detail="x y was $start and is $now"
    awk '{exit !($3 - $1 > 0.5)}' <<<"$start $now"
}
wait_for 30 "the robot did not move 0.5 m forward" moved_half_a_meter
awk '{d = $4 - $2; exit !(d < 0.05 && d > -0.05)}' <<<"$start $now" \
    || fail "the robot did not drive straight: x y was $start and is $now"
echo "pai_bot moved from x y = $start to $now"

echo "--- 5/5 stop"
kill -INT -- "-$command_pid" 2>/dev/null || true
command_pid=""
sleep 2
before=$(position) || true
sleep 1
after=$(position) || true
{ [ -n "$before" ] && [ "$before" = "$after" ]; } \
    || fail "the robot does not stop without commands: ${before:-unknown}, then ${after:-unknown}"
echo "without commands, pai_bot stands still at x y = $after"
stop_all || fail "Gazebo did not stop"
echo "no Gazebo process is left"

echo "PASS: lesson 04"
