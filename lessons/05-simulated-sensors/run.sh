#!/usr/bin/env bash
# Lesson 05 demo: start pai_bot with its sensors, read both, and find the nearest obstacle.
# Fails if any step fails. Every wait has a time limit. Leaves no Gazebo process behind.
set -eo pipefail

export ROS_DOMAIN_ID=70
export GZ_PARTITION="pai_lesson_05_$$"  # keeps other Gazebo programs on this machine out
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/setup.bash

work=$(mktemp -d)

fail() {
    echo "FAIL: lesson 05: $1" >&2
    echo "warnings and errors in the output of the launch file:" >&2
    grep -E '\[(WARN|ERROR)\]|\[Err\]|terminate called' "$work/launch.log" \
        | cut -c1-300 | head -n 20 >&2 || true
    echo "its last lines:" >&2
    grep -v 'Created service' "$work/launch.log" | cut -c1-300 | tail -n 10 >&2 || true
    exit 1
}

# setsid gives each program and its children one process group of their own.
# Programs that a script starts with & ignore Ctrl+C; env turns it on again.
groups=()
start() {  # log name, command
    local log="$work/$1.log"
    shift
    setsid env --default-signal=INT "$@" >"$log" 2>&1 &
    groups+=($!)
}
start launch ros2 launch pai_bringup sensors.launch.py
launch_pid=${groups[0]}

# Seconds since the computer started. Unlike the time of day, nobody can set this clock.
uptime_s() { cut -d. -f1 /proc/uptime; }

# Stop like Ctrl+C. The Gazebo server does not always react; the launch file then kills it
# after 15 s. Whatever still runs after 30 s is killed here, and makes stop_all fail.
stop_all() {
    local group left=0
    for group in "${groups[@]}"; do
        # The launch file passes Ctrl+C on to its programs. The other groups get it directly.
        if [ "$group" = "$launch_pid" ]; then
            kill -INT "$group" 2>/dev/null || true
        else
            kill -INT -- "-$group" 2>/dev/null || true
        fi
    done
    for group in "${groups[@]}"; do
        for _ in $(seq 60); do
            pgrep -g "$group" >/dev/null || continue 2
            sleep 0.5
        done
        pgrep -a -g "$group" >&2 || true
        kill -KILL -- "-$group" 2>/dev/null || true
        left=1
    done
    return "$left"
}
cleanup() {
    stop_all || true
    rm -rf "$work"
}
trap cleanup EXIT

# Repeat a check until it passes. Fail when the launch file stops or the time is over.
detail=""
wait_for() {  # seconds, message, check with its arguments
    local limit=$1 message=$2 end
    end=$(($(uptime_s) + limit))
    shift 2
    until "$@"; do
        kill -0 "$launch_pid" 2>/dev/null || fail "$message (the launch file stopped)"
        [ "$(uptime_s)" -lt "$end" ] || fail "$message (waited $limit s)${detail:+: $detail}"
        sleep 0.5
    done
    detail=""
}

# Read one message, or one field of it, into the variable "answer".
read_topic() {  # topic, type, options
    answer=$(timeout -k 5 15 ros2 topic echo --once "$@" 2>/dev/null) && [ -n "$answer" ]
}
is_near() {  # value, expected, tolerance
    awk -v a="$1" -v b="$2" -v t="$3" 'BEGIN {d = a - b; exit !(a != "" && d <= t && d >= -t)}'
}
check_frame() {  # topic, type, frame
    read_topic "$1" "$2" --field header.frame_id || return 1
    answer=$(head -n 1 <<<"$answer")
    detail="frame_id is '$answer'"
    [ "$answer" = "$3" ]
}
coordinate() { awk -v key="$1:" '$1 == key {printf "%.3f", $2; exit}' <<<"$answer"; }

echo "--- 1/5 both sensors report, each in its own frame"
wait_for 90 "no scan in the frame lidar_link" \
    check_frame /scan sensor_msgs/msg/LaserScan lidar_link
echo "/scan: frame_id lidar_link"
wait_for 60 "no IMU data in the frame sensor" \
    check_frame /imu/data_raw sensor_msgs/msg/Imu sensor
echo "/imu/data_raw: frame_id sensor"

# The tolerances: five standard deviations of the noise, and 0.01 m for the image from which
# Gazebo reads the ranges. The distances and the noise are in the design note.
echo "--- 2/5 the box is 1.70 m ahead of the lidar"
wait_for 30 "no scan" read_topic /scan sensor_msgs/msg/LaserScan --full-length --field ranges
ahead=$(grep -oE '[0-9]+\.[0-9]+(e-?[0-9]+)?|inf|nan' <<<"$answer" | sed -n 181p)
is_near "${ahead/inf/999}" 1.70 0.06 || fail "ray 180 says '$ahead' m, and the box is 1.70 m away"
printf 'ray 180, straight ahead: %.3f m\n' "$ahead"

echo "--- 3/5 at rest, the accelerometer feels the floor"
wait_for 30 "no IMU data" read_topic /imu/data_raw sensor_msgs/msg/Imu --field linear_acceleration
up=$(coordinate z)
is_near "$up" 9.8 0.25 || fail "the acceleration along z is '$up', not 9.8 m/s^2"
echo "acceleration along z: $up m/s^2"

echo "--- 4/5 the nearest obstacle is the wall, 0.95 m to the right"
start nearest ros2 run pai_bringup nearest_obstacle
start in_base ros2 run pai_bringup obstacle_in_base
wait_for 30 "no point from nearest_obstacle" \
    read_topic /nearest_obstacle geometry_msgs/msg/PointStamped --field point
x=$(coordinate x) y=$(coordinate y)
# On a flat wall, noise can make any ray within 0.35 m of the nearest point the shortest.
{ is_near "$y" -0.95 0.06 && is_near "$x" 0 0.35; } \
    || fail "the nearest obstacle is at x=$x y=$y in lidar_link, not at x=0 y=-0.95"
echo "in lidar_link: x=$x y=$y"
wait_for 30 "no point from obstacle_in_base" \
    read_topic /obstacle_in_base geometry_msgs/msg/PointStamped
x=$(coordinate x) y=$(coordinate y)
{ grep -q 'frame_id: base_link' <<<"$answer" && is_near "$y" -0.95 0.06 && is_near "$x" 0.10 0.35; } \
    || fail "the nearest obstacle is at x=$x y=$y in base_link, not at x=0.10 y=-0.95"
echo "in base_link:  x=$x y=$y (another scan, so the noise differs)"

echo "--- 5/5 stop"
stop_all || fail "not every program stopped"
echo "no Gazebo process is left"

echo "PASS: lesson 05"
