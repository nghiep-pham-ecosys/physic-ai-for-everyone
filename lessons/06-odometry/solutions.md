# Lesson 06 solutions / Lời giải Bài 06

Every result below was run in the devcontainer. The last digits change from run to run. /
Mọi kết quả dưới đây đều đã được chạy thật trong devcontainer. Các chữ số cuối thay đổi sau mỗi lần chạy.

## 1. The other way round / Chạy theo chiều ngược lại

Start the two nodes, wait for `watching: drive now`, then drive: /
Khởi động hai node, chờ dòng `watching: drive now`, rồi cho robot chạy:

```bash
ros2 run pai_bringup wheel_odometry
ros2 run pai_bringup compare_odometry --ros-args -p topics:="['/wheel_odometry/odom', '/diff_drive_controller/odom']"
ros2 run pai_bringup drive_route --ros-args -p other_direction:=true
```

| Without the factor / Không có hệ số | Believed position / Vị trí robot tin | Believed heading / Hướng robot tin |
| --- | --- | --- |
| left turns, as in the lesson / rẽ trái, như trong bài | x = -0.90 m, y = -0.53 m | -28° |
| right turns / rẽ phải | x = 0.21 m, y = 1.01 m | +27° |

- EN: **To the left of the start, and the heading is too far left.** The robot turns further than its wheels say. On the way with right turns, it believes that it has turned right by less than it did. So its heading stays too far left, and the last side of the rectangle leads it to the left of the start. y points to the left, so y is positive.
- VI: **Ở bên trái điểm xuất phát, và hướng bị lệch sang trái.** Robot quay nhiều hơn mức bánh xe báo. Khi chỉ rẽ phải, nó tin rằng mình đã rẽ phải ít hơn thực tế. Vì vậy hướng mà nó tin bị lệch sang trái, và cạnh cuối của hình chữ nhật dẫn nó sang bên trái điểm xuất phát. Trục y hướng sang trái, nên y dương.
- EN: The two results are not exact mirror images. The other way round, the robot first turns by almost half a turn, so the error of the heading is there from the first side on.
- VI: Hai kết quả không đối xứng hoàn toàn. Khi chạy ngược lại, robot quay gần nửa vòng ngay từ đầu, nên hướng đã sai từ cạnh đầu tiên.
- EN: The factor still helps. The controller, with 0.92, ended 0.030 m and 1.1° off in this direction. The robot is the same on both sides, so one factor serves left and right turns.
- VI: Hệ số vẫn giúp được. Controller, với 0.92, kết thúc lệch 0.030 m và 1.1° theo chiều này. Robot giống nhau ở hai bên, nên một hệ số dùng được cho cả rẽ trái và rẽ phải.
- EN: `drive_route` moves the first corner 0.3 m to the right for this direction. Without that, the corner would be exactly behind the robot, and chance would decide which way it turns.
- VI: Ở chiều này, `drive_route` dời góc đầu tiên sang phải 0.3 m. Nếu không, góc đó nằm đúng phía sau robot, và may rủi sẽ quyết định nó quay về phía nào.
- EN: `test_exercise_1_the_other_direction_errs_to_the_other_side` in `test/test_odometry_drive.py` checks both directions.
- VI: `test_exercise_1_the_other_direction_errs_to_the_other_side` trong `test/test_odometry_drive.py` kiểm tra cả hai chiều.

## 2. The factor from turns on the spot / Hệ số từ các lần quay tại chỗ

The answer is `ros2_ws/src/pai_bringup/pai_bringup/spot_factor.py`. /
Lời giải là `ros2_ws/src/pai_bringup/pai_bringup/spot_factor.py`.

```bash
ros2 run pai_bringup spot_factor
```

```text
turned 372 degrees: factor 0.898
turned -371 degrees: factor 0.898
```

- EN: The robot turns a little more than 360°, because it needs time to stop. That does no harm: the program compares the wheels with the true turn, whatever its size.
- VI: Robot quay hơn 360° một chút, vì nó cần thời gian để dừng. Điều đó không sao: chương trình so bánh xe với góc quay thật, dù góc đó là bao nhiêu.
- EN: **About 0.90 is smaller than 0.92, because the drive is different.** Here the robot turns steadily almost all the time. On a route it also starts and ends many turns, and drives along gentle curves. While the turn rate changes at low speed, the wheels report the turn more truly. A route mixes both, so its best factor is larger.
- VI: **Khoảng 0.90 nhỏ hơn 0.92, vì kiểu chạy khác nhau.** Ở đây robot quay đều gần như suốt thời gian. Trên một đường chạy, nó còn bắt đầu và kết thúc nhiều lần quay, và đi theo các đoạn cong nhẹ. Khi tốc độ quay thay đổi lúc robot chạy chậm, bánh xe báo góc quay đúng hơn. Đường chạy trộn cả hai, nên hệ số tốt nhất của nó lớn hơn.
- EN: **It is not a better setting.** It is right for a robot that turns on the spot all day. With 0.90, our recorded drives around the box and the cylinder would have ended 0.16 to 0.31 m off. This is the lesson again: test a factor on the kind of drive that you need, and not on the one that gave it to you.
- VI: **Đó không phải là thiết lập tốt hơn.** Nó đúng với một robot cả ngày chỉ quay tại chỗ. Với 0.90, các lần chạy đã ghi của chúng tôi quanh cái hộp và hình trụ sẽ kết thúc lệch 0.16 đến 0.31 m. Đây lại là điều bài học muốn nói: hãy kiểm tra hệ số trên kiểu chạy mà bạn cần, chứ không phải trên lần chạy đã cho bạn hệ số đó.
- EN: `test_exercise_2_the_factor` checks the formula, and `test_exercise_2_turns_on_the_spot_need_a_smaller_factor` runs the program in the simulation.
- VI: `test_exercise_2_the_factor` kiểm tra công thức, và `test_exercise_2_turns_on_the_spot_need_a_smaller_factor` chạy chương trình trong mô phỏng.
