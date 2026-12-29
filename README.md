# Physical AI for Everyone

[English](#english) · [Tiếng Việt](#tiếng-việt)

## English

### Vision

An open-source Physical AI curriculum that combines theory, hands-on practice
and simulation, so anyone can learn how intelligent robots perceive, decide and
act. Lessons are written in English first, with a Vietnamese translation.

Stack: ROS 2 Jazzy and Gazebo Harmonic on Ubuntu 24.04, with an Astro
Starlight documentation site.

### Website

Read the course at <https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/>.
The site in `site/` is built and deployed to GitHub Pages by
`.github/workflows/pages.yml` on each push to `main` that changes `site/`,
`ros2_ws/` or the workflow itself.

### Status

**Phase 0 is done (`v0.1.0`). Phase 1 (Robot Body) is in progress**, with all
five of its lessons on the site in English and Vietnamese. Phase 2 (Navigation)
has started with lesson 06:

| Lesson | What it teaches | What is tested |
| --- | --- | --- |
| 01: ROS 2 essentials ([page](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/lessons/01-ros2-essentials/), [folder](lessons/01-ros2-essentials/)) | Nodes, topics, services, parameters, launch files and colcon, with a publisher and a subscriber in Python | Beat-counting logic, launch file, solutions of the code exercises (5 to 7) |
| 02: Coordinate frames and TF2 ([page](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/lessons/02-tf2/), [folder](lessons/02-tf2/)) | Rigid transforms, the REP-105 frames, static and dynamic transforms, lookups and the TF tree | 2D transform math, and tf2 against the same transforms composed by hand; the exercises have written solutions only |
| 03: Robot description with URDF and xacro ([page](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/lessons/03-robot-description/), [folder](lessons/03-robot-description/)) | Links, joints and inertia, xacro, `robot_state_publisher` and joint states, with the first description of the course robot `pai_bot` | The link tree, masses and inertia, every number against the [design note](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/project/pai-bot-design/), the launch file, solutions of exercises 1 and 3 |
| 04: pai_bot in a Gazebo world ([page](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/lessons/04-gazebo-world/), [folder](lessons/04-gazebo-world/)) | Worlds and models, simulation time, the bridge to ROS 2, friction, and driving with `ros2_control`, all without a GUI | The world file, the controllers against the robot, every number against the design note, a simulated drive with braking and turning, solutions of exercises 1 and 2 |
| 05: Simulated sensors ([page](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/lessons/05-simulated-sensors/), [folder](lessons/05-simulated-sensors/)) | What an IMU and a 2D lidar measure, sensor frames, rate, noise, time stamps and quality of service, with a node that finds the nearest obstacle | The scan logic with synthetic scans, every lidar ray against the world, the IMU against the simulated motion, every number against the design note, solutions of exercises 1 and 2 |
| 06: Odometry and its error ([page](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/lessons/06-odometry/), [folder](lessons/06-odometry/)) | The pose from the wheel angles, how wrong it is, and why one correction factor does not remove the whole error | The math with made-up wheels, our node and the controller against the simulated truth on a drive around a rectangle, every number against the design note, solutions of exercises 1 and 2 |

On every pull request and every push to `main`, the `ci-ros` workflow builds the
development image and runs `just build`, `just test` and `just lesson 01`
to `just lesson 06` in it, without a GUI.

The
[roadmap](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/project/roadmap/) shows every phase.

### What is in this repository

| File | Purpose |
| --- | --- |
| `README.md` | This overview |
| `LICENSE` | Apache License 2.0 — applies to source code |
| `LICENSE-CONTENT` | CC BY 4.0 — applies to lesson text, figures and videos |
| `CONTRIBUTING.md` | How to contribute |
| `CODE_OF_CONDUCT.md` | Contributor Covenant 2.1 |
| `CLAUDE.md` | Working rules for the Claude Code assistant |
| `.github/` | CI and site deployment workflows, pull request and issue templates |
| `docker/`, `.devcontainer/` | CPU development image and VS Code devcontainer |
| `justfile` | Task runner: `just build`, `just test`, `just lesson NN`, `just clean`, `just site-dev`, `just site-build` |
| `lessons/` | One folder per lesson: overview, exercises, solutions and `run.sh`, the headless check |
| `ros2_ws/` | ROS 2 workspace: `pai_basics` (code and tests of lessons 01 and 02), `pai_description` (the robot `pai_bot`, lesson 03) and `pai_bringup` (the Gazebo world, the drive, the sensors and the odometry, lessons 04 to 06) |
| `site/` | Astro Starlight website (EN/VI) |
| `tools/record/` | Records the simulation videos of lessons 04 and 05 |

### Setup

The development environment is a Docker image with ROS 2 Jazzy, Gazebo
Harmonic (via `ros_gz`), `just` and Node.js LTS. It also has `xacro`,
`robot_state_publisher`, RViz, `robot_localization`, `ros2_control`,
`ros2_controllers`, `gz_ros2_control`, `slam_toolbox` and parts of Nav2. It needs
only a CPU.

1. Install [Docker](https://docs.docker.com/get-started/get-docker/) and
   [VS Code](https://code.visualstudio.com/) with the
   [Dev Containers](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers)
   extension. On Windows, use WSL 2 and enable Docker Desktop's WSL integration.
2. Clone this repository and open it in VS Code.
3. Run **Dev Containers: Reopen in Container**. The first build downloads the
   base image and takes a while.
4. In the container terminal, check the environment:

   ```bash
   printenv ROS_DISTRO   # jazzy
   ros2 pkg list
   gz sim --version
   ```

The repository is mounted at `/workspace`. Without VS Code, build the image
with `docker build -f docker/Dockerfile -t pai-dev:cpu .`.

### Licenses

- Code: [Apache License 2.0](LICENSE).
- Lesson content (text, figures, videos): [CC BY 4.0](LICENSE-CONTENT).

### Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Tiếng Việt

### Tầm nhìn

Một giáo trình Physical AI mã nguồn mở, kết hợp lý thuyết, thực hành và mô
phỏng, để ai cũng có thể học cách robot thông minh cảm nhận, ra quyết định và
hành động. Bài học được viết bằng tiếng Anh trước, kèm bản dịch tiếng Việt.

Nền tảng: ROS 2 Jazzy và Gazebo Harmonic trên Ubuntu 24.04, cùng trang tài liệu
Astro Starlight.

### Website

Đọc giáo trình tại <https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/>.
Site trong `site/` được build và deploy lên GitHub Pages bởi
`.github/workflows/pages.yml` mỗi lần push lên `main` có thay đổi trong `site/`,
`ros2_ws/` hoặc chính workflow đó.

### Trạng thái

**Phase 0 đã xong (`v0.1.0`). Phase 1 (Thân robot) đang làm**, với đủ năm bài học
trên site bằng tiếng Anh và tiếng Việt. Phase 2 (Điều hướng) đã bắt đầu với bài 06:

| Bài | Dạy gì | Phần nào có test |
| --- | --- | --- |
| 01: Nền tảng ROS 2 ([trang](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/vi/lessons/01-ros2-essentials/), [thư mục](lessons/01-ros2-essentials/)) | Node, topic, service, parameter, launch file và colcon, với một publisher và một subscriber bằng Python | Phần đếm nhịp, launch file, lời giải các bài tập viết code (5 đến 7) |
| 02: Hệ tọa độ và TF2 ([trang](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/vi/lessons/02-tf2/), [thư mục](lessons/02-tf2/)) | Phép biến đổi cứng, các frame theo REP-105, transform tĩnh và động, tra cứu transform và cây TF | Phép biến đổi 2D, và tf2 so với cùng các phép biến đổi ghép bằng tay; bài tập chỉ có lời giải viết |
| 03: Mô tả robot bằng URDF và xacro ([trang](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/vi/lessons/03-robot-description/), [thư mục](lessons/03-robot-description/)) | Link, joint và quán tính, xacro, `robot_state_publisher` và joint state, với bản mô tả đầu tiên của robot khóa học `pai_bot` | Cây link, khối lượng và quán tính, mọi con số so với [bản ghi thiết kế](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/project/pai-bot-design/) (tiếng Anh), launch file, lời giải bài tập 1 và 3 |
| 04: pai_bot trong thế giới Gazebo ([trang](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/vi/lessons/04-gazebo-world/), [thư mục](lessons/04-gazebo-world/)) | Thế giới và model, thời gian mô phỏng, cầu nối sang ROS 2, ma sát, và lái robot bằng `ros2_control`, tất cả không cần GUI | File thế giới, controller so với robot, mọi con số so với bản ghi thiết kế, một lần chạy mô phỏng có phanh và quay, lời giải bài tập 1 và 2 |
| 05: Cảm biến mô phỏng ([trang](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/vi/lessons/05-simulated-sensors/), [thư mục](lessons/05-simulated-sensors/)) | IMU và lidar 2D đo gì, frame của cảm biến, tần số, nhiễu, mốc thời gian và quality of service, với một node tìm vật cản gần nhất | Phần xử lý lượt quét với dữ liệu tự tạo, từng tia lidar so với thế giới, IMU so với chuyển động mô phỏng, mọi con số so với bản ghi thiết kế, lời giải bài tập 1 và 2 |
| 06: Odometry và sai số của nó ([trang](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/vi/lessons/06-odometry/), [thư mục](lessons/06-odometry/)) | Pose tính từ góc bánh xe, nó sai bao nhiêu, và vì sao một hệ số hiệu chỉnh không xóa được toàn bộ sai số | Phần tính toán với bánh xe tự tạo, node của chúng ta và controller so với giá trị thật trong mô phỏng khi chạy quanh hình chữ nhật, mọi con số so với bản ghi thiết kế, lời giải bài tập 1 và 2 |

Ở mỗi pull request và mỗi lần push lên `main`, workflow `ci-ros` build image phát
triển rồi chạy `just build`, `just test` và `just lesson 01` đến `just lesson 06`
trong đó, không cần GUI.

[Lộ trình](https://nghiep-pham-ecosys.github.io/physic-ai-for-everyone/vi/project/roadmap/) cho biết mọi giai đoạn.

### Repo này có gì

| File | Mục đích |
| --- | --- |
| `README.md` | Tổng quan này |
| `LICENSE` | Apache License 2.0 — áp dụng cho mã nguồn |
| `LICENSE-CONTENT` | CC BY 4.0 — áp dụng cho nội dung bài học, hình và video |
| `CONTRIBUTING.md` | Hướng dẫn đóng góp |
| `CODE_OF_CONDUCT.md` | Bộ quy tắc ứng xử Contributor Covenant 2.1 |
| `CLAUDE.md` | Quy tắc làm việc cho trợ lý Claude Code |
| `.github/` | Workflow CI và deploy site, mẫu pull request và issue |
| `docker/`, `.devcontainer/` | Image phát triển CPU và devcontainer cho VS Code |
| `justfile` | Công cụ chạy lệnh: `just build`, `just test`, `just lesson NN`, `just clean`, `just site-dev`, `just site-build` |
| `lessons/` | Mỗi bài một thư mục: tổng quan, bài tập, lời giải và `run.sh`, phần kiểm tra không cần GUI |
| `ros2_ws/` | Workspace ROS 2: `pai_basics` (code và test của bài 01 và 02), `pai_description` (robot `pai_bot`, bài 03) và `pai_bringup` (thế giới Gazebo, hệ truyền động, cảm biến và odometry, bài 04 đến 06) |
| `site/` | Website Astro Starlight (EN/VI) |
| `tools/record/` | Ghi các video mô phỏng của bài 04 và 05 |

### Cài đặt

Môi trường phát triển là một Docker image có sẵn ROS 2 Jazzy, Gazebo Harmonic
(qua `ros_gz`), `just` và Node.js LTS. Image còn có `xacro`,
`robot_state_publisher`, RViz, `robot_localization`, `ros2_control`,
`ros2_controllers`, `gz_ros2_control`, `slam_toolbox` và một số phần của Nav2.
Chỉ cần CPU.

1. Cài [Docker](https://docs.docker.com/get-started/get-docker/) và
   [VS Code](https://code.visualstudio.com/) kèm extension
   [Dev Containers](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers).
   Trên Windows, dùng WSL 2 và bật WSL integration trong Docker Desktop.
2. Clone repo này và mở bằng VS Code.
3. Chạy **Dev Containers: Reopen in Container**. Lần build đầu phải tải image
   gốc nên sẽ mất một lúc.
4. Trong terminal của container, kiểm tra môi trường:

   ```bash
   printenv ROS_DISTRO   # jazzy
   ros2 pkg list
   gz sim --version
   ```

Repo được mount tại `/workspace`. Nếu không dùng VS Code, build image bằng
`docker build -f docker/Dockerfile -t pai-dev:cpu .`.

### Giấy phép

- Mã nguồn: [Apache License 2.0](LICENSE).
- Nội dung bài học (văn bản, hình, video): [CC BY 4.0](LICENSE-CONTENT).

### Đóng góp

Xem [CONTRIBUTING.md](CONTRIBUTING.md) và [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
