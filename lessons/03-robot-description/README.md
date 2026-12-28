# Lesson 03: Robot description with URDF and xacro

[English](#english) · [Tiếng Việt](#tiếng-việt)

## English

**Objectives:** explain links, joints and inertia; tell which joints move; write a description with xacro, with each number in one place; publish it with `robot_state_publisher`; check it without a GUI.

**Run it** inside the devcontainer:

```bash
just lesson 03
```

The command builds the workspace, expands the description of `pai_bot`, starts `description.launch.py`, then checks the frame tree, a fixed transform and a wheel that turns. It prints `PASS: lesson 03`, or stops with an error.

The full lesson is on the website under Lessons. The code is in `ros2_ws/src/pai_description`. Every number of the robot comes from the design note, on the website under Project. See [exercises.md](exercises.md) and [solutions.md](solutions.md).

## Tiếng Việt

**Mục tiêu:** giải thích link, joint và quán tính; biết joint nào chuyển động; viết mô tả bằng xacro, mỗi con số chỉ nằm một chỗ; phát mô tả bằng `robot_state_publisher`; kiểm tra không cần GUI.

**Chạy** trong devcontainer:

```bash
just lesson 03
```

Lệnh này build workspace, khai triển mô tả của `pai_bot`, khởi động `description.launch.py`, rồi kiểm tra cây frame, một transform cố định và một bánh xe đang quay. Lệnh in ra `PASS: lesson 03`, hoặc dừng lại và báo lỗi.

Toàn bộ bài học nằm trên website, mục Bài học. Code ở `ros2_ws/src/pai_description`. Mọi con số của robot lấy từ bản ghi thiết kế (tiếng Anh) trên website, mục Dự án. Xem [exercises.md](exercises.md) và [solutions.md](solutions.md).
