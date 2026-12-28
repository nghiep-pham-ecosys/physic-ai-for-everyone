# Lesson 04 exercises / Bài tập Bài 04

Start the simulation in one terminal, and use a second one for the commands. /
Khởi động mô phỏng ở một terminal, và dùng terminal thứ hai cho các lệnh.

```bash
source ros2_ws/install/setup.bash
ros2 launch pai_bringup sim.launch.py
```

Stop it with Ctrl+C and start it again when you want the robot back at the start. /
Dừng bằng Ctrl+C rồi khởi động lại khi bạn muốn robot về vị trí ban đầu.

## 1. Add an obstacle / Thêm một vật cản

- EN: Write `block.sdf`: one static model named `block`, a cube with sides of 0.20 m, with a collision and a visual. Put it in the running world, 1.0 m ahead of the robot, with `ros2 run ros_gz_sim create`. Predict the x position at which the robot stops when it drives at the block. Then drive at 0.3 m/s for a few seconds and compare three numbers: your prediction, the pose from Gazebo, and the position in `/diff_drive_controller/odom`. Why do two of them differ? The size of the block is for practice; it is not part of the course world.
- VI: Viết `block.sdf`: một model tĩnh tên `block`, khối lập phương cạnh 0.20 m, có collision và visual. Đặt nó vào thế giới đang chạy, cách robot 1.0 m về phía trước, bằng `ros2 run ros_gz_sim create`. Dự đoán vị trí x mà robot dừng lại khi lái thẳng vào khối này. Sau đó lái với 0.3 m/s trong vài giây và so sánh ba con số: dự đoán của bạn, vị trí do Gazebo báo, và vị trí trong `/diff_drive_controller/odom`. Vì sao có hai số khác nhau? Kích thước khối chỉ để luyện tập, không thuộc thế giới của khóa học.

## 2. Drive a given distance / Đi đúng một quãng đường

- EN: Write a node that drives the robot 1.0 m forward and stops. It sends one speed for some time, then zero, and measures the time with the clock of the simulation. The robot needs time to speed up and to brake: how long must you send the speed? Work it out on paper first, for 0.3 m/s and the limit of 1.0 m/s². What changes for a distance of only 0.02 m?
- VI: Viết một node cho robot tiến 1.0 m rồi dừng. Node gửi một vận tốc trong một khoảng thời gian, sau đó gửi 0, và đo thời gian bằng đồng hồ của mô phỏng. Robot cần thời gian để tăng tốc và để phanh: phải gửi vận tốc trong bao lâu? Hãy tính trên giấy trước, với 0.3 m/s và giới hạn 1.0 m/s². Nếu quãng đường chỉ là 0.02 m thì có gì khác?

## 3. Break the simulation / Làm hỏng mô phỏng

- EN: Make one mistake at a time, run `just lesson 04`, and undo it. (a) In `controllers.yaml`, change `left_wheel_joint` to `left_joint`. (b) In `pai_bot_sim.urdf.xacro`, delete the `<gazebo>` block with the plugin. (c) In `run.sh`, send the command to `/cmd_vel`. At which step does each run stop, and what does the output say? Which of these mistakes does `just test` find without starting the simulation?
- VI: Mỗi lần tạo một lỗi, chạy `just lesson 04`, rồi hoàn tác. (a) Trong `controllers.yaml`, đổi `left_wheel_joint` thành `left_joint`. (b) Trong `pai_bot_sim.urdf.xacro`, xóa khối `<gazebo>` có plugin. (c) Trong `run.sh`, gửi lệnh đến `/cmd_vel`. Mỗi lần chạy dừng ở bước nào, và kết quả in ra nói gì? `just test` tìm được lỗi nào mà không cần khởi động mô phỏng?
