# Lesson 06: Odometry and its error

[English](#english) · [Tiếng Việt](#tiếng-việt)

## English

**Objectives:** compute the pose of a robot from the angles of its wheels; measure how wrong it is against the simulated truth; correct the turns with one factor; explain why one factor cannot remove the whole error.

**Run it** inside the devcontainer:

```bash
just lesson 06
```

The command builds the workspace, starts `sim.launch.py` and two copies of our own odometry node, one without and one with the factor. It drives `pai_bot` once around a rectangle and compares every odometry with the true pose from Gazebo. Without the factor, the position must end more than 0.40 m off. With it, the controller must stay within 0.15 m and 6 degrees, and our node must agree with the controller within 0.01 m. It prints `PASS: lesson 06`, or stops with an error. Every wait has a time limit, and no Gazebo process is left behind. It needs no GPU and no display.

The full lesson is on the website under Lessons. The code is in `ros2_ws/src/pai_bringup`. Every number comes from the design note, on the website under Project. See [exercises.md](exercises.md) and [solutions.md](solutions.md).

## Tiếng Việt

**Mục tiêu:** tính vị trí và hướng của robot từ góc quay của hai bánh xe; đo xem nó sai bao nhiêu so với giá trị thật trong mô phỏng; hiệu chỉnh các lần quay bằng một hệ số; giải thích vì sao một hệ số không xóa được toàn bộ sai số.

**Chạy** trong devcontainer:

```bash
just lesson 06
```

Lệnh này build workspace, khởi động `sim.launch.py` và hai bản của node odometry do chúng ta viết, một bản không có hệ số và một bản có. Nó cho `pai_bot` chạy một vòng quanh hình chữ nhật và so từng odometry với vị trí thật từ Gazebo. Khi không có hệ số, vị trí cuối phải lệch hơn 0.40 m. Khi có hệ số, controller chỉ được lệch tối đa 0.15 m và 6 độ, còn node của chúng ta phải khớp với controller trong vòng 0.01 m. Lệnh in ra `PASS: lesson 06`, hoặc dừng lại và báo lỗi. Mọi lần chờ đều có giới hạn thời gian, và không còn tiến trình Gazebo nào sót lại. Không cần GPU, cũng không cần màn hình.

Toàn bộ bài học nằm trên website, mục Bài học. Code ở `ros2_ws/src/pai_bringup`. Mọi con số lấy từ bản ghi thiết kế (tiếng Anh) trên website, mục Dự án. Xem [exercises.md](exercises.md) và [solutions.md](solutions.md).
