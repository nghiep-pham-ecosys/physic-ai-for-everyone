# Lesson 05 solutions / Lời giải Bài 05

Every result below was run in the devcontainer. The noise changes the last digits. /
Mọi kết quả dưới đây đều đã được chạy thật trong devcontainer. Nhiễu làm các chữ số cuối thay đổi.

## 1. Is the way ahead free? / Đường phía trước có trống không?

The answer is `ros2_ws/src/pai_bringup/pai_bringup/free_ahead.py`. /
Lời giải là `ros2_ws/src/pai_bringup/pai_bringup/free_ahead.py`.

| Rays ahead / Các tia phía trước | Answer / Trả lời | Why / Vì sao |
| --- | --- | --- |
| all / tất cả `inf` | `range_max` | Free as far as the lidar can see / Trống trong toàn tầm đo |
| one / một tia `-inf` | 0 | Something is there, too close to measure / Có vật ở đó, quá gần để đo |
| one / một tia `nan` | the smallest of the others / giá trị nhỏ nhất trong các tia còn lại | That ray says nothing / Tia đó không cho biết gì |
| all / tất cả `nan`, or an empty scan / hoặc lượt quét rỗng | `None` | Nobody knows / Không ai biết |

- EN: The last row matters most. "I do not know" is not "free": a robot that mixes them up drives into the wall when its lidar fails. `None` forces the caller to decide.
- VI: Hàng cuối quan trọng nhất. "Tôi không biết" không phải là "trống": robot nào lẫn lộn hai điều này sẽ đâm vào tường khi lidar hỏng. `None` buộc nơi gọi hàm phải quyết định.
- EN: For angles from 0 to 359 degrees, 359 is one degree to the right of straight ahead. `math.remainder(angle, math.tau)` turns it into -1.
- VI: Với góc từ 0 đến 359 độ, 359 là lệch một độ về bên phải so với thẳng phía trước. `math.remainder(angle, math.tau)` đổi nó thành -1.
- EN: Do not trust the simulator with `-inf`. When we put a block 0.03 m ahead of the lidar, where the robot touches it, most rays gave `inf`. So `free_ahead` would call this way free. Stop before an obstacle is that close.
- VI: Đừng tin `-inf` của trình mô phỏng. Khi chúng tôi đặt một khối cách lidar 0.03 m về phía trước, đúng chỗ robot chạm vào nó, hầu hết các tia cho `inf`. Khi đó `free_ahead` sẽ báo đường trống. Hãy dừng trước khi vật cản đến gần như vậy.
- EN: `test/test_scan.py` checks these cases with made-up scans, and `test_exercise_1_the_free_way_ahead` in `test/test_sensors.py` finds the box at 1.70 m in a simulated scan.
- VI: `test/test_scan.py` kiểm tra các trường hợp này với lượt quét tự tạo, còn `test_exercise_1_the_free_way_ahead` trong `test/test_sensors.py` tìm ra cái hộp ở 1.70 m trong một lượt quét mô phỏng.

## 2. Seen from the robot / Nhìn từ robot

The answer is `ros2_ws/src/pai_bringup/pai_bringup/obstacle_in_base.py`. Run both nodes: /
Lời giải là `ros2_ws/src/pai_bringup/pai_bringup/obstacle_in_base.py`. Chạy cả hai node:

```bash
ros2 run pai_bringup nearest_obstacle
ros2 run pai_bringup obstacle_in_base
```

- EN: On paper: the lidar is 0.10 m ahead of `base_link` and looks in the same direction. So add 0.10 to x and keep y. The nearest point of the wall is at (0, -0.95) for the lidar, and at **(0.10, -0.95)** for `base_link`. The noise moves x by some centimeters to both sides, because the wall is flat.
- VI: Trên giấy: lidar nằm trước `base_link` 0.10 m và nhìn cùng hướng. Vậy cộng 0.10 vào x và giữ nguyên y. Điểm gần nhất của bức tường là (0, -0.95) đối với lidar, và là **(0.10, -0.95)** đối với `base_link`. Nhiễu làm x lệch vài centimet về hai phía, vì bức tường phẳng.
- EN: The node reads the frame from the header of each point and asks tf2 for the transform. So it still works when somebody moves the lidar. The conversion itself is `apply` from lesson 02.
- VI: Node đọc frame từ header của từng điểm và hỏi tf2 phép biến đổi. Vì vậy nó vẫn đúng khi có người dời lidar. Phép đổi chính là hàm `apply` của bài 02.
- EN: The new point keeps the time stamp of the scan. It says when the obstacle was seen, not when the node did the math.
- VI: Điểm mới giữ mốc thời gian của lượt quét. Mốc đó cho biết vật cản được nhìn thấy lúc nào, không phải node tính toán lúc nào.
- EN: `test_the_nearest_obstacle_is_the_wall_and_exercise_2` compares both points of the same scan, and `run.sh` checks the result too.
- VI: `test_the_nearest_obstacle_is_the_wall_and_exercise_2` so hai điểm của cùng một lượt quét, và `run.sh` cũng kiểm tra kết quả.

## 3. Break the sensors / Làm hỏng cảm biến

All three stop at step 1. / Cả ba đều dừng ở bước 1.

**(a) A wrong frame / Sai frame**

```text
FAIL: lesson 05: no scan in the frame lidar_link (waited 90 s): frame_id is 'laser_link'
```

- EN: The scans arrive and their numbers are right. But no part of the robot is called `laser_link`, so nobody can say where the obstacles are. A program that ignores the frame, like `nearest_obstacle`, notices nothing.
- VI: Các lượt quét vẫn đến và con số vẫn đúng. Nhưng robot không có phần nào tên `laser_link`, nên không ai biết vật cản nằm ở đâu. Chương trình bỏ qua frame, như `nearest_obstacle`, sẽ không nhận ra gì.

**(b) No plugin and (c) no bridge / Không có plugin và không có cầu nối**

```text
FAIL: lesson 05: no scan in the frame lidar_link (waited 90 s)
```

- EN: Both times no scan arrives. Look for `/scan` on both sides of the bridge:
- VI: Cả hai lần đều không có lượt quét nào đến. Hãy tìm `/scan` ở cả hai phía của cầu nối:

| | `gz topic -i -t /scan` | `ros2 topic info /scan` |
| --- | --- | --- |
| (b) no plugin / không có plugin | `No publishers on topic [/scan]` | `Publisher count: 1` |
| (c) no bridge / không có cầu nối | one publisher / có một publisher | `Unknown topic '/scan'` |

- EN: In (b), the bridge offers `/scan` in ROS 2 and waits for data that nobody makes. A topic with a publisher does not mean that messages arrive. The IMU works in both cases, because it has its own plugin and its own bridge.
- VI: Ở (b), cầu nối mở sẵn `/scan` trong ROS 2 và chờ dữ liệu mà không ai tạo ra. Topic có publisher không có nghĩa là có message đến. IMU vẫn hoạt động trong cả hai trường hợp, vì nó có plugin riêng và cầu nối riêng.
