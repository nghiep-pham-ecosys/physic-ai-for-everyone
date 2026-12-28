# Lesson 03 solutions / Lời giải Bài 03

Every result below was run in the devcontainer. /
Mọi kết quả dưới đây đều đã được chạy thật trong devcontainer.

## 1. Add a part / Thêm một bộ phận

The answer is `ros2_ws/src/pai_description/urdf/lesson03_mast.urdf.xacro`. /
Lời giải là `ros2_ws/src/pai_description/urdf/lesson03_mast.urdf.xacro`.

```bash
ros2 launch pai_description description.launch.py model:=ros2_ws/src/pai_description/urdf/lesson03_mast.urdf.xacro
ros2 run tf2_ros tf2_echo base_link mast
```

- EN: `sensor` is at (0.10, 0, 0.10) in `base_link`, and the mount is 0.02 m high. The mast starts on top of it, at `Translation: [0.100, 0.000, 0.120]`. The frame is at the foot of the mast, so the middle of the cylinder is half its length higher: `visual`, `collision` and `inertial` all need that offset.
- VI: `sensor` ở (0.10, 0, 0.10) trong `base_link`, và giá cảm biến cao 0.02 m. Cột bắt đầu từ đỉnh giá, tại `Translation: [0.100, 0.000, 0.120]`. Frame nằm ở chân cột, nên tâm hình trụ cao hơn nửa chiều dài: cả `visual`, `collision` và `inertial` đều cần độ lệch đó.
- EN: The file reuses `mount_height` and the macros from the included file, so it repeats no number of the robot. `test/test_lesson03_solutions.py` checks this answer.
- VI: File dùng lại `mount_height` và các macro từ file được include, nên không lặp lại số nào của robot. `test/test_lesson03_solutions.py` kiểm tra lời giải này.

## 2. Break the tree / Làm hỏng cây

- EN: `xacro` reports nothing in both cases, and exits with 0. It expands macros; it does not know what a joint is.
- VI: `xacro` không báo gì trong cả hai trường hợp, và thoát với mã 0. Nó chỉ khai triển macro, không biết joint là gì.

**A parent that does not exist / Parent không tồn tại**

`robot_state_publisher` stops at once (the first message is shortened) / dừng ngay (thông báo đầu đã rút gọn):

```text
Error:   Failed to build tree: parent link [chassis] of joint [sensor_joint] not found.  This is not valid according to the URDF spec. [...]
terminate called after throwing an instance of 'std::runtime_error'
  what():  Unable to initialize urdf::model from robot description
[ERROR] [robot_state_publisher-1]: process has died [pid 43, exit code -6, ...]
```

- EN: The message names the joint and the missing link. The launch file itself keeps running, because the wheel node is still alive. So read the log: a running launch file does not mean that the robot is there.
- VI: Thông báo nêu đúng joint và link bị thiếu. Bản thân launch file vẫn chạy, vì node bánh xe còn sống. Vì vậy hãy đọc log: launch file đang chạy không có nghĩa là robot đã có mặt.

**Two parents / Hai parent**

```text
[robot_state_publisher]: Robot initialized
```

- EN: That is all. No error and no warning, and `sensor` gets only one of its two parents. In our run it stayed under `base_link`. When we renamed `extra_joint` to `top_joint`, `view_frames` showed `body_link` as the parent instead, and the sensor was at (-0.05, 0, 0.05), in the middle of the body. In the runs we made, the joint whose name comes last in the alphabet won. Do not rely on that.
- VI: Chỉ có vậy. Không lỗi, không cảnh báo, và `sensor` chỉ nhận một trong hai parent. Trong lần chạy của chúng tôi, nó vẫn nằm dưới `base_link`. Khi đổi tên `extra_joint` thành `top_joint`, `view_frames` lại cho thấy parent là `body_link`, và cảm biến ở (-0.05, 0, 0.05), ngay giữa thân xe. Trong các lần chạy đó, joint có tên đứng cuối theo bảng chữ cái thắng. Đừng dựa vào điều này.

**Which check catches them / Phép kiểm nào bắt được**

- EN: `test_file_expands_to_a_valid_tree` in `test/test_description.py` catches both. It reports `joint sensor_joint: parent chassis does not exist` and `link sensor has two parents: base_link and body_link`. This is why the package has its own tree check: the second mistake passes every tool.
- VI: `test_file_expands_to_a_valid_tree` trong `test/test_description.py` bắt được cả hai. Test báo `joint sensor_joint: parent chassis does not exist` và `link sensor has two parents: base_link and body_link`. Đó là lý do package có phép kiểm cây riêng: lỗi thứ hai lọt qua mọi công cụ.

## 3. One number, once / Một con số, một chỗ

```bash
cd ros2_ws/src/pai_description
cp -r urdf /tmp/urdf_big
sed -i 's/name="wheel_radius" value="0.05"/name="wheel_radius" value="0.06"/' /tmp/urdf_big/pai_bot.urdf.xacro
diff <(xacro urdf/pai_bot.urdf.xacro) <(xacro /tmp/urdf_big/pai_bot.urdf.xacro)
```

- EN: Apart from the comment with the file name, nine lines change: the radius in four shapes (two wheels, visual and collision), the inertia of both wheels, and the height of the body, the caster and the sensor.
- VI: Ngoài dòng chú thích chứa tên file, có chín dòng thay đổi: bán kính trong bốn hình (hai bánh, visual và collision), quán tính của hai bánh, và độ cao của thân xe, caster và cảm biến.

| Part / Bộ phận | z in `base_link`, 0.05 | z in `base_link`, 0.06 |
| --- | --- | --- |
| `body_link` | 0.05 | 0.04 |
| `caster_link` | -0.025 | -0.035 |
| `sensor` | 0.10 | 0.09 |

- EN: `base_link` is on the wheel axis, so larger wheels lift it by 0.01 m. The caster must still touch the ground, so it moves down by 0.01 m inside `base_link`. The body rests on the caster, and the sensor on the body, so they follow.
- VI: `base_link` nằm trên trục bánh xe, nên bánh lớn hơn nâng nó lên 0.01 m. Caster vẫn phải chạm đất, nên nó hạ 0.01 m trong `base_link`. Thân xe tựa trên caster, và cảm biến đặt trên thân xe, nên chúng đi theo.
- EN: In the design note, `wheel_radius` is no longer true, and neither is `brake_limit_with_wheels`, which depends on the inertia of the wheels. The wheels' own centers are now 0.01 m higher above the ground, so the center of mass (`com_height`) rises a little and `brake_limit` falls a little. `just test` would report all of this. The solution test makes the change in a temporary copy, so the real file keeps 0.05.
- VI: Trong bản ghi thiết kế, `wheel_radius` không còn đúng, và `brake_limit_with_wheels` cũng vậy, vì nó phụ thuộc quán tính của bánh xe. Tâm của hai bánh giờ cao hơn 0.01 m so với mặt đất, nên khối tâm (`com_height`) cao lên một chút và `brake_limit` giảm một chút. `just test` sẽ báo tất cả những điều này. Test của lời giải thay đổi trên một bản sao tạm, nên file thật vẫn giữ 0.05.
