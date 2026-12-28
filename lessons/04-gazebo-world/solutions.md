# Lesson 04 solutions / Lời giải Bài 04

Every result below was run in the devcontainer. /
Mọi kết quả dưới đây đều đã được chạy thật trong devcontainer.

## 1. Add an obstacle / Thêm một vật cản

The answer is `ros2_ws/src/pai_bringup/worlds/lesson04_block.sdf`. /
Lời giải là `ros2_ws/src/pai_bringup/worlds/lesson04_block.sdf`.

```bash
ros2 run ros_gz_sim create -file ros2_ws/src/pai_bringup/worlds/lesson04_block.sdf -name block -x 1.0 -z 0.1
timeout 6 ros2 topic pub --rate 10 /diff_drive_controller/cmd_vel geometry_msgs/msg/TwistStamped '{twist: {linear: {x: 0.3}}}'
gz model -m pai_bot -p
ros2 topic echo --once /diff_drive_controller/odom --field pose.pose.position
```

- EN: The position of the block is its center, so `-z 0.1` puts it on the ground. Its near side is at 1.0 - 0.1 = 0.90 m. The front of the body is 0.13 m ahead of `base_link` (0.36 / 2 - 0.05). So `base_link` stops at 0.90 - 0.13 = **0.77 m**.
- VI: Vị trí của khối là tâm của nó, nên `-z 0.1` đặt nó nằm trên mặt đất. Mặt gần của nó ở 1.0 - 0.1 = 0.90 m. Mặt trước thân xe cách `base_link` 0.13 m về phía trước (0.36 / 2 - 0.05). Vậy `base_link` dừng ở 0.90 - 0.13 = **0.77 m**.

| Source / Nguồn | x |
| --- | --- |
| Prediction / Dự đoán | 0.77 m |
| Gazebo | 0.770 m |
| Odometry | 1.590 m |

- EN: Gazebo agrees with the prediction. The odometry does not: it counts the turns of the wheels, and they kept turning and slipped on the floor. The robot believes that it drove straight through the block. Its wheels alone cannot tell it otherwise, so it needs sensors that look at the world. Your odometry value depends on how long you drive.
- VI: Gazebo khớp với dự đoán. Odometry thì không: nó đếm số vòng quay của bánh xe, mà bánh xe vẫn quay và trượt trên sàn. Robot tin rằng nó đã chạy xuyên qua khối. Chỉ dựa vào bánh xe thì nó không thể biết là sai, nên nó cần cảm biến để quan sát thế giới. Giá trị odometry của bạn phụ thuộc vào thời gian lái.
- EN: `test_exercise_1_a_block_stops_the_robot_but_not_its_odometry` in `test/test_simulation.py` checks this answer.
- VI: `test_exercise_1_a_block_stops_the_robot_but_not_its_odometry` trong `test/test_simulation.py` kiểm tra lời giải này.

## 2. Drive a given distance / Đi đúng một quãng đường

The answer is `pai_bringup/straight_drive.py` (the plan) and `pai_bringup/drive_distance.py` (the node). /
Lời giải là `pai_bringup/straight_drive.py` (phần tính toán) và `pai_bringup/drive_distance.py` (node).

```bash
ros2 run pai_bringup drive_distance --ros-args -p distance:=1.0 -p speed:=0.3
```

- EN: The robot speeds up and brakes at the same rate. While it speeds up it falls behind, and while it brakes it gains the same distance. So the time is simply distance / speed: 1.0 / 0.3 = 3.33 s. The robot needs 0.3 s more to brake.
- VI: Robot tăng tốc và phanh với cùng một gia tốc. Khi tăng tốc nó bị hụt một đoạn, khi phanh nó đi thêm đúng đoạn đó. Vậy thời gian chỉ là quãng đường / vận tốc: 1.0 / 0.3 = 3.33 s. Robot cần thêm 0.3 s để phanh.
- EN: To reach 0.3 m/s and stop again, the robot needs 0.3² / 1.0 = 0.09 m. For 0.02 m there is no room for that. The best speed is then √(0.02 · 1.0) = 0.141 m/s, for 0.141 s.
- VI: Để đạt 0.3 m/s rồi dừng lại, robot cần 0.3² / 1.0 = 0.09 m. Với 0.02 m thì không đủ chỗ. Khi đó vận tốc tốt nhất là √(0.02 · 1.0) = 0.141 m/s, trong 0.141 s.

| `distance` | Speed and time / Vận tốc và thời gian | Gazebo |
| --- | --- | --- |
| 1.0 m | 0.300 m/s, 3.333 s | 1.002 m |
| 0.02 m | 0.141 m/s, 0.141 s | 0.023 m |
| -0.52 m | -0.300 m/s, 1.733 s | -0.522 m |

- EN: The small error comes from the timer: the node sends a command every 0.02 s, so it stops up to 0.02 s late. On a busy computer the error is larger. The node sets `use_sim_time` itself. With the wall clock it would be right only while the simulation runs exactly at real time.
- VI: Sai số nhỏ đến từ timer: node gửi lệnh mỗi 0.02 s, nên có thể dừng trễ đến 0.02 s. Trên máy đang bận, sai số lớn hơn. Node tự đặt `use_sim_time`. Nếu dùng đồng hồ treo tường, nó chỉ đúng khi mô phỏng chạy đúng bằng thời gian thực.
- EN: `test/test_straight_drive.py` checks the plan, and `test_exercise_2_drives_the_given_distance` drives it in Gazebo.
- VI: `test/test_straight_drive.py` kiểm tra phần tính toán, còn `test_exercise_2_drives_the_given_distance` lái thử trong Gazebo.

## 3. Break the simulation / Làm hỏng mô phỏng

The lines are shortened. / Các dòng đã được rút gọn.

**(a) A joint that does not exist / Joint không tồn tại** — step / bước 3

```text
FAIL: lesson 04: the two controllers are not active (waited 60 s): diff_drive_controller inactive,joint_state_broadcaster active
[controller_manager]: Unable to activate controller 'diff_drive_controller' since the command interface 'left_joint/velocity' is not available.
```

- EN: The message names the joint. The simulation itself runs on, and so does `joint_state_broadcaster`: a running simulation does not mean that the robot can drive.
- VI: Thông báo nêu đúng tên joint. Bản thân mô phỏng vẫn chạy, và `joint_state_broadcaster` cũng vậy: mô phỏng đang chạy không có nghĩa là robot lái được.

**(b) No plugin / Không có plugin** — step / bước 3

```text
FAIL: lesson 04: the two controllers are not active (waited 60 s): there is no controller manager
```

- EN: The robot stands in the world and looks fine. But the controller manager lives in the plugin, so there is nothing that could load a controller.
- VI: Robot vẫn đứng trong thế giới và trông bình thường. Nhưng controller manager nằm trong plugin, nên không có gì để nạp controller.

**(c) The wrong topic / Sai topic** — step / bước 4

```text
FAIL: lesson 04: the robot did not move 0.5 m forward (waited 30 s): x y was 0.000003 -0.000000 and is 0.000003 -0.000000
```

- EN: This is the quiet one. Everything is active and nothing reports an error, because sending to a topic without a listener is allowed. `ros2 topic info /cmd_vel` would show a subscription count of 0.
- VI: Đây là lỗi thầm lặng. Mọi thứ đều hoạt động và không có báo lỗi nào, vì gửi đến một topic không ai nghe là điều được phép. `ros2 topic info /cmd_vel` sẽ cho thấy số subscription bằng 0.

**Which mistakes `just test` finds without the simulation / `just test` tìm được lỗi nào khi không có mô phỏng**

- EN: (a) and (b), within a few seconds: `test_the_controller_names_joints_and_frames_that_exist` and `test_the_plugin_loads_the_controller_file` in `test/test_robot.py`. It does not find (c), because the mistake is in `run.sh`. Only a drive in the simulator shows that. This is why the lesson has both kinds of check.
- VI: (a) và (b), trong vài giây: `test_the_controller_names_joints_and_frames_that_exist` và `test_the_plugin_loads_the_controller_file` trong `test/test_robot.py`. Nó không tìm được (c), vì lỗi nằm trong `run.sh`. Chỉ khi lái thật trong trình mô phỏng mới thấy. Vì vậy bài học có cả hai loại kiểm tra.
