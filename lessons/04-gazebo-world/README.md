# Lesson 04: pai_bot in a Gazebo world

[English](#english) · [Tiếng Việt](#tiếng-việt)

## English

**Objectives:** read a Gazebo world; start it without a GUI and put a robot in it; explain simulation time and the bridge between Gazebo and ROS 2; drive the robot with `ros2_control`.

**Run it** inside the devcontainer:

```bash
just lesson 04
```

The command builds the workspace, starts `sim.launch.py`, waits for `/clock`, finds `pai_bot` in the world and checks that both controllers are active. Then it drives the robot forward, checks with Gazebo that it moved, and stops everything. It prints `PASS: lesson 04`, or stops with an error. Every wait has a time limit, and no Gazebo process is left behind.

The full lesson is on the website under Lessons. The code is in `ros2_ws/src/pai_bringup`. Every number of the world and the controllers comes from the design note, on the website under Project. See [exercises.md](exercises.md) and [solutions.md](solutions.md).

## Tiếng Việt

**Mục tiêu:** đọc một thế giới Gazebo; khởi động nó không cần GUI và đặt robot vào đó; giải thích thời gian mô phỏng và cầu nối giữa Gazebo và ROS 2; lái robot bằng `ros2_control`.

**Chạy** trong devcontainer:

```bash
just lesson 04
```

Lệnh này build workspace, khởi động `sim.launch.py`, chờ `/clock`, tìm `pai_bot` trong thế giới và kiểm tra cả hai controller đang hoạt động. Sau đó lệnh lái robot tiến lên, hỏi Gazebo xem robot có di chuyển không, rồi dừng tất cả. Lệnh in ra `PASS: lesson 04`, hoặc dừng lại và báo lỗi. Mọi lần chờ đều có giới hạn thời gian, và không còn tiến trình Gazebo nào sót lại.

Toàn bộ bài học nằm trên website, mục Bài học. Code ở `ros2_ws/src/pai_bringup`. Mọi con số của thế giới và của controller lấy từ bản ghi thiết kế (tiếng Anh) trên website, mục Dự án. Xem [exercises.md](exercises.md) và [solutions.md](solutions.md).
