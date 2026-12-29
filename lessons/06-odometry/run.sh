#!/usr/bin/env bash
# Lesson 06 demo: drive pai_bot once around a rectangle and compare its odometry with the truth.
# Fails if any step fails. Every wait has a time limit. Leaves no Gazebo process behind.
set -eo pipefail

# The source of these numbers is the design note on the site: project/pai-bot-design.
separation_factor=0.92
uncorrected_position=0.40  # m, at least
corrected_position=0.15    # m, at most
corrected_heading=6        # degrees, at most
same_position=0.01         # m, at most
home_position=0.10         # m, at most: where the true drive must end
home_heading=2             # degrees, at most
drive_limit=240            # s of real time for the drive

export ROS_DOMAIN_ID=73
export GZ_PARTITION="pai_lesson_06_$$"  # keeps other Gazebo programs on this machine out
source /opt/ros/jazzy/setup.bash
source ros2_ws/install/setup.bash

work=$(mktemp -d)

fail() {
    echo "FAIL: lesson 06: $1" >&2
    echo "warnings and errors in the output of the launch file:" >&2
    grep -E '\[(WARN|ERROR)\]|\[Err\]|terminate called' "$work/launch.log" \
        | cut -c1-300 | head -n 20 >&2 || true
    for log in "$work"/*.log; do
        echo "last lines of $(basename "$log"):" >&2
        grep -v 'Created service' "$log" | cut -c1-300 | tail -n 5 >&2 || true
    done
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
start launch ros2 launch pai_bringup sim.launch.py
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

controller=/diff_drive_controller/odom

echo "--- 1/5 the controller works, and says how good its odometry is"
controller_is_active() {
    local list
    list=$(timeout -k 5 15 ros2 control list_controllers 2>/dev/null) || return 1
    grep -qE '^diff_drive_controller .* active' <<<"$list"
}
wait_for 90 "diff_drive_controller is not active" controller_is_active
covariance_is_set() {  # pose or twist
    local values
    values=$(timeout -k 5 15 ros2 topic echo --once --full-length "$controller" \
        nav_msgs/msg/Odometry --field "$1.covariance" 2>/dev/null) || return 1
    detail="$1.covariance is $(tr -d '\n' <<<"$values" | cut -c1-120)"
    grep -qE '[1-9]' <<<"${values#*[}"
}
wait_for 30 "the pose of the odometry has no covariance" covariance_is_set pose
wait_for 30 "the speed of the odometry has no covariance" covariance_is_set twist
echo "$controller: the covariances of pose and twist are not 0"

echo "--- 2/5 two copies of our own node, without and with the factor"
start uncorrected ros2 run pai_bringup wheel_odometry --ros-args \
    -r __node:=uncorrected -p separation_factor:=1.0
start corrected ros2 run pai_bringup wheel_odometry --ros-args \
    -r __node:=corrected -p separation_factor:="$separation_factor"
start compare ros2 run pai_bringup compare_odometry --ros-args \
    -p topics:="['/uncorrected/odom', '/corrected/odom', '$controller']"
says() { grep -q "$2" "$work/$1.log"; }
wait_for 60 "not every odometry arrives" says compare watching
echo "all three odometries and the true pose arrive"

echo "--- 3/5 drive around a rectangle of 3.0 m by 2.5 m (about 50 s)"
start drive ros2 run pai_bringup drive_route
wait_for "$drive_limit" "the robot did not come back" says drive 'back at the start'
wait_for 60 "no report from compare_odometry" says compare "^/corrected/odom and $controller"
grep -E '^(truth|note|/)' "$work/compare.log"

echo "--- 4/5 how far is each one off?"
value() {  # topic, words before the number
    grep "^$1 " "$work/compare.log" | grep -oE "$2 +-?[0-9.]+" | grep -oE '[-0-9.]+$'
}
# compare_odometry must have seen the whole drive, and that ends where it began.
holds() { awk "BEGIN {exit !($1)}"; }
x=$(value truth x) y=$(value truth y) heading=$(value truth heading) || true
{ [ -n "$x" ] && [ -n "$y" ] && [ -n "$heading" ] \
    && holds "sqrt(($x)^2 + ($y)^2) <= $home_position && ($heading)^2 <= $home_heading^2"; } \
    || fail "the report is not about a whole drive: it ends at x=$x y=$y, heading $heading"
turned_off() { grep "^$1 " "$work/compare.log" | sed -E 's/.*end: [0-9.]+ m ([0-9.]+) deg.*/\1/'; }

off=$(value /uncorrected/odom 'end:')
holds "$off > $uncorrected_position" \
    || fail "without the factor, only $off m off; expected more than $uncorrected_position m"
echo "without the factor: $off m off, more than $uncorrected_position m"
off=$(value "$controller" 'end:') turned=$(turned_off "$controller")
holds "$off <= $corrected_position && $turned <= $corrected_heading" \
    || fail "the controller is $off m and $turned degrees off; allowed: $corrected_position m and $corrected_heading degrees"
echo "the controller, with the factor: $off m and $turned degrees off"
apart=$(awk -v a="$(value /corrected/odom x)" -v b="$(value /corrected/odom y)" \
    -v c="$(value "$controller" x)" -v d="$(value "$controller" y)" \
    'BEGIN {if (a == "" || b == "" || c == "" || d == "") exit 1
            printf "%.3f", sqrt((a - c)^2 + (b - d)^2)}') || fail "a position is missing in the report"
holds "$apart <= $same_position" || fail "at the end, our node and the controller are $apart m apart"
# The route is closed: a node that mirrors the way would end in the right place too.
apart=$(grep "^/corrected/odom and $controller:" "$work/compare.log" | grep -oE '[0-9.]+ m apart' | cut -d' ' -f1)
[ -n "$apart" ] || fail "compare_odometry did not compare our node with the controller"
holds "$apart <= $same_position" || fail "on the way, our node and the controller are $apart m apart"
echo "our own node and the controller: never more than $apart m apart"

echo "--- 5/5 stop"
stop_all || fail "not every program stopped"
echo "no Gazebo process is left"

echo "PASS: lesson 06"
