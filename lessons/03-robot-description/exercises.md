# Lesson 03 exercises / Bài tập Bài 03

Work in `ros2_ws/src/pai_description/urdf/`. After you add a file there, run `just build`. /
Làm bài trong `ros2_ws/src/pai_description/urdf/`. Sau khi thêm file vào đó, hãy chạy `just build`.

To publish a file of your own, pass its path to the launch file. /
Để phát file của bạn, hãy đưa đường dẫn của nó cho launch file.

```bash
source ros2_ws/install/setup.bash
ros2 launch pai_description description.launch.py model:=ros2_ws/src/pai_description/urdf/my_robot.urdf.xacro
```

## 1. Add a part / Thêm một bộ phận

- EN: Write `my_robot.urdf.xacro`. It includes `pai_bot.urdf.xacro` and adds a link `mast`: a cylinder 0.20 m tall with a radius of 0.01 m and a mass of 0.05 kg. It stands on top of the sensor mount, on a fixed joint whose parent is `sensor`. Predict where `mast` is in `base_link`, then check it with `tf2_echo`. These numbers are for practice; they are not part of `pai_bot`.
- VI: Viết `my_robot.urdf.xacro`. File này include `pai_bot.urdf.xacro` và thêm link `mast`: hình trụ cao 0.20 m, bán kính 0.01 m, khối lượng 0.05 kg. Nó đứng trên đỉnh giá cảm biến, qua một joint cố định có parent là `sensor`. Dự đoán vị trí của `mast` trong `base_link`, rồi kiểm tra bằng `tf2_echo`. Các số này chỉ để luyện tập, không thuộc `pai_bot`.

## 2. Break the tree / Làm hỏng cây

- EN: Make two copies of `pai_bot.urdf.xacro`. In the first, change the parent of `sensor_joint` to `chassis`, a link that does not exist. In the second, add a joint `extra_joint` from `body_link` to `sensor`, so that `sensor` has two parents. Run `xacro` on each copy, then launch it. What do `xacro` and `robot_state_publisher` report? Which check in `just test` would catch each mistake?
- VI: Tạo hai bản sao của `pai_bot.urdf.xacro`. Ở bản thứ nhất, đổi parent của `sensor_joint` thành `chassis`, một link không tồn tại. Ở bản thứ hai, thêm joint `extra_joint` từ `body_link` đến `sensor`, để `sensor` có hai parent. Chạy `xacro` trên từng bản, rồi launch nó. `xacro` và `robot_state_publisher` báo gì? Phép kiểm nào trong `just test` bắt được từng lỗi?

## 3. One number, once / Một con số, một chỗ

- EN: Copy the whole `urdf` folder. In the copy, change `wheel_radius` from 0.05 to 0.06, in that one line only. Expand both versions and compare them with `diff`. Which lines changed? Explain why the sensor moved, although you did not touch it. Then say which numbers of the design note would no longer be true.
- VI: Sao chép cả thư mục `urdf`. Trong bản sao, đổi `wheel_radius` từ 0.05 thành 0.06, chỉ ở đúng dòng đó. Khai triển cả hai bản và so sánh bằng `diff`. Những dòng nào đã đổi? Giải thích vì sao cảm biến dịch chỗ dù bạn không đụng đến nó. Sau đó cho biết những số nào trong bản ghi thiết kế không còn đúng.
