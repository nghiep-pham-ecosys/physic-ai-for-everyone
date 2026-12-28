# Lesson 05: Simulated sensors: IMU and 2D lidar

[English](#english) · [Tiếng Việt](#tiếng-việt)

## English

**Objectives:** explain what an IMU and a 2D lidar measure; add both to a simulated robot; read their messages, with frames, time stamps and quality of service; handle noise and invalid values; turn a scan into an answer.

**Run it** inside the devcontainer:

```bash
just lesson 05
```

The command builds the workspace, starts `sensors.launch.py` and waits for both sensors. It checks the frame of each message, the distance to the box ahead, and the acceleration at rest. Then it finds the nearest obstacle, once in the frame of the lidar and once in `base_link`, and stops everything. It prints `PASS: lesson 05`, or stops with an error. Every wait has a time limit, and no Gazebo process is left behind. It needs no GPU and no display.

The full lesson is on the website under Lessons. The code is in `ros2_ws/src/pai_bringup`. Every sensor setting comes from the design note, on the website under Project. See [exercises.md](exercises.md) and [solutions.md](solutions.md).

## Tiếng Việt

**Mục tiêu:** giải thích IMU và lidar 2D đo gì; gắn cả hai lên robot mô phỏng; đọc message của chúng, cùng với frame, mốc thời gian và quality of service; xử lý nhiễu và giá trị không hợp lệ; biến một lượt quét thành câu trả lời.

**Chạy** trong devcontainer:

```bash
just lesson 05
```

Lệnh này build workspace, khởi động `sensors.launch.py` và chờ cả hai cảm biến. Nó kiểm tra frame của từng message, khoảng cách đến cái hộp phía trước, và gia tốc khi đứng yên. Sau đó nó tìm vật cản gần nhất, một lần trong frame của lidar và một lần trong `base_link`, rồi dừng tất cả. Lệnh in ra `PASS: lesson 05`, hoặc dừng lại và báo lỗi. Mọi lần chờ đều có giới hạn thời gian, và không còn tiến trình Gazebo nào sót lại. Không cần GPU, cũng không cần màn hình.

Toàn bộ bài học nằm trên website, mục Bài học. Code ở `ros2_ws/src/pai_bringup`. Mọi thiết lập của cảm biến lấy từ bản ghi thiết kế (tiếng Anh) trên website, mục Dự án. Xem [exercises.md](exercises.md) và [solutions.md](solutions.md).
