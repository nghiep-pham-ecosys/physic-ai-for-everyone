# Lesson 05 exercises / Bài tập Bài 05

Start the simulation in one terminal, and use a second one for the commands. /
Khởi động mô phỏng ở một terminal, và dùng terminal thứ hai cho các lệnh.

```bash
source ros2_ws/install/setup.bash
ros2 launch pai_bringup sensors.launch.py
```

## 1. Is the way ahead free? / Đường phía trước có trống không?

- EN: Write a function `free_ahead` in plain Python. It takes the values of a scan and an angle, looks only at the rays within this angle on both sides of straight ahead, and returns how far the way is free. In the lesson, `nearest` throws away every invalid value. Here that would be a mistake. What should your function answer when all rays ahead are `inf`? When one is `-inf`? When all are `nan`? Test it with scans that you make up, also with an empty one. Then try a scan whose angles run from 0 to 359 degrees.
- VI: Viết hàm `free_ahead` bằng Python thuần. Hàm nhận các giá trị của một lượt quét và một góc, chỉ xét những tia nằm trong góc này về hai phía của hướng thẳng trước mặt, và trả về đường trống dài bao nhiêu. Trong bài, `nearest` bỏ hết giá trị không hợp lệ. Ở đây làm vậy là sai. Hàm nên trả lời gì khi mọi tia phía trước đều là `inf`? Khi có một tia là `-inf`? Khi tất cả là `nan`? Hãy thử với những lượt quét tự tạo, kể cả lượt quét rỗng. Sau đó thử một lượt quét có góc chạy từ 0 đến 359 độ.

## 2. Seen from the robot / Nhìn từ robot

- EN: `nearest_obstacle` publishes a point in `lidar_link`. The rest of the robot thinks in `base_link`. Write a node that receives each point, converts it to `base_link` and publishes it again. First work out on paper where the nearest point of the wall must be in `base_link`. Do not type the position of the lidar into your code: ask tf2. Which time stamp does the new point get?
- VI: `nearest_obstacle` phát một điểm trong `lidar_link`. Phần còn lại của robot dùng `base_link`. Viết một node nhận từng điểm, đổi sang `base_link` rồi phát lại. Trước hết hãy tính trên giấy xem điểm gần nhất của bức tường phải nằm ở đâu trong `base_link`. Đừng gõ vị trí của lidar vào code: hãy hỏi tf2. Điểm mới mang mốc thời gian nào?

## 3. Break the sensors / Làm hỏng cảm biến

- EN: Make one mistake at a time, run `just lesson 05`, and undo it. (a) In `pai_bot_sensors.urdf.xacro`, change the `gz_frame_id` of the lidar to `laser_link`. (b) In `pai_world.sdf`, delete the plugin `gz::sim::systems::Sensors`. (c) In `sensors.launch.py`, delete the line that bridges `/scan`. Which step finds each mistake? Two of them end with the same message. Which command tells them apart?
- VI: Mỗi lần tạo một lỗi, chạy `just lesson 05`, rồi hoàn tác. (a) Trong `pai_bot_sensors.urdf.xacro`, đổi `gz_frame_id` của lidar thành `laser_link`. (b) Trong `pai_world.sdf`, xóa plugin `gz::sim::systems::Sensors`. (c) Trong `sensors.launch.py`, xóa dòng làm cầu nối cho `/scan`. Bước nào tìm ra từng lỗi? Có hai lỗi kết thúc với cùng một thông báo. Lệnh nào phân biệt được chúng?
