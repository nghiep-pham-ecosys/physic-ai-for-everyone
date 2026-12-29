# Lesson 06 exercises / Bài tập Bài 06

Start the simulation in one terminal, and use others for the commands. /
Khởi động mô phỏng ở một terminal, và dùng các terminal khác cho các lệnh.

```bash
source ros2_ws/install/setup.bash
ros2 launch pai_bringup sim.launch.py
```

## 1. The other way round / Chạy theo chiều ngược lại

- EN: In the lesson, `pai_bot` drives around the rectangle with left turns only, and the wheels without the factor place it to the right of the start. Now it drives the other way round, with right turns only. Predict first: on which side of the start will the wheels place the robot, and will the believed heading be too far left or too far right? Write your answer down. Then check it with `wheel_odometry`, `compare_odometry` and `drive_route --ros-args -p other_direction:=true`. Does the factor 0.92 still help?
- VI: Trong bài, `pai_bot` chạy quanh hình chữ nhật và chỉ rẽ trái, còn bánh xe khi không có hệ số thì đặt nó ở bên phải điểm xuất phát. Bây giờ robot chạy ngược lại và chỉ rẽ phải. Hãy dự đoán trước: bánh xe sẽ đặt robot ở phía nào của điểm xuất phát, và hướng mà nó tin sẽ lệch sang trái hay sang phải? Viết câu trả lời ra giấy. Sau đó kiểm tra bằng `wheel_odometry`, `compare_odometry` và `drive_route --ros-args -p other_direction:=true`. Hệ số 0.92 có còn giúp được không?

## 2. The factor from turns on the spot / Hệ số từ các lần quay tại chỗ

- EN: Write a program that finds the factor again, but only from turns on the spot: one full turn to the left and one to the right. Read the wheel angles from `/joint_states` and the true turn from Gazebo. Careful: a heading jumps from +180 to -180 degrees, so add up small changes. Compare your factor with 0.92. Why are they different? Would your factor be a better setting for the controller?
- VI: Viết một chương trình tìm lại hệ số, nhưng chỉ từ các lần quay tại chỗ: một vòng sang trái và một vòng sang phải. Đọc góc bánh xe từ `/joint_states` và góc quay thật từ Gazebo. Cẩn thận: hướng nhảy từ +180 sang -180 độ, nên hãy cộng dồn các thay đổi nhỏ. So hệ số của bạn với 0.92. Vì sao chúng khác nhau? Hệ số của bạn có phải là thiết lập tốt hơn cho controller không?
