---
title: 'Kế hoạch: Giai đoạn 2, điều hướng'
description: Sáu bài của giai đoạn 2, các phép kiểm tra cần có, và kết quả chạy SLAM, AMCL và Nav2 với pai_bot trên CPU.
---

Trang này lên kế hoạch cho giai đoạn 2 của [lộ trình](/physic-ai-for-everyone/vi/project/roadmap/) trước khi viết bài nào. Thứ tự bài và các dung sai lấy từ một lần kiểm tra làm trước: SLAM, định vị và Nav2 với `pai_bot` trong thế giới của [bài 05](/physic-ai-for-everyone/vi/lessons/05-simulated-sensors/), không có card đồ họa.

**Trạng thái:** đang làm. [Bài 06](/physic-ai-for-everyone/vi/lessons/06-odometry/) đã có, năm bài còn lại đã lên kế hoạch. Người phụ trách dự án đã duyệt các con số có dấu **[A]** ngày 2026-12-28, và các con số mới cho bài 06, có dấu **[B]**, ngày 2026-12-29. Nếu bài học cho thấy số nào sai thì phải duyệt lại số đó.

## Các bài theo thứ tự

| Bài | Chủ đề | Sau đó robot có thể |
| --- | --- | --- |
| 06 | Odometry và sai số của nó | nói mình đang ở đâu, và sai bao nhiêu |
| 07 | Hợp nhất cảm biến | giữ đúng hướng nhờ gyroscope |
| 08 | SLAM | vẽ bản đồ trong khi chạy |
| 09 | Định vị | tìm vị trí của mình trên bản đồ đã lưu |
| 10 | Một đích đến với Nav2 | tự đi vòng qua vật cản |
| 11 | Behavior tree | quyết định phải làm gì khi đường bị chặn |

Mỗi bài có trang tiếng Anh và tiếng Việt, `just lesson NN`, test trong `just test`, và lời giải viết sẵn. Tất cả chạy không cần màn hình.

**Vì sao theo thứ tự này.** [REP-105](https://www.ros.org/reps/rep-0105.html) chia vị trí của robot thành hai phần. `odom` → `base_link` thì mượt nhưng trôi dần. `map` → `odom` sửa phần trôi và có thể nhảy. Bài 06 và 07 dựng phần thứ nhất, bài 08 và 09 dựng phần thứ hai. [Nav2 cần cả hai](https://docs.nav2.org/jazzy/getting_started/navigation_concepts/state_estimation/).

**Lần kiểm tra nói gì về thứ tự.** SLAM, AMCL và Nav2 cũng chạy được khi chỉ có odometry từ bánh xe. Vậy về kỹ thuật, bài 08 không bắt buộc phải có bài 07. Bài 07 đứng trước vì nó bỏ được sai số góc quay mà giai đoạn 1 để lại, và vì nó đổi chương trình phát `odom` → `base_link`. Nó không làm mọi con số tốt lên: xem [Kết quả đo](#kết-quả-đo).

## Những lỗi giai đoạn 1 để lại

| Lỗi | Xử lý ở đâu |
| --- | --- |
| Khi quay tại chỗ, robot quay nhiều hơn 8 đến 11 % so với những gì bánh xe báo ([bản ghi thiết kế](/physic-ai-for-everyone/project/pai-bot-design/#what-the-simulation-showed), tiếng Anh) | Bài 06 đo và hiệu chỉnh, bài 07 thay bằng gyroscope |
| Gyroscope mô phỏng không có bias | Bài 07 thêm bias rồi loại bỏ nó |
| `orientation_covariance` bằng 0, trong khi IMU không đo hướng. [Message](https://github.com/ros2/common_interfaces/blob/jazzy/sensor_msgs/msg/Imu.msg) và [REP-145](https://www.ros.org/reps/rep-0145.html) yêu cầu phần tử đầu tiên là -1 | Bài 07 sửa message |
| Covariance của odometry bánh xe cũng bằng 0. Đó là [mặc định của controller](https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html). | Bài 06 đặt giá trị, bài 07 dùng chúng |

## Bài 06: Odometry và sai số của nó

**Mục tiêu.** Tính vị trí và hướng từ góc quay của hai bánh xe. Giải thích vì sao sai số tăng không giới hạn, và vì sao một sai số nhỏ về hướng trở thành sai số lớn về vị trí.

**Người học làm** một node biến `/joint_states` thành vị trí và hướng, và một chương trình so sánh kết quả với vị trí thật từ Gazebo. Sau đó họ tìm khoảng cách bánh xe khớp với các lần quay. Controller có sẵn tham số cho việc này, [`wheel_separation_multiplier`](https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html).

**Kiểm tra tự động.** Chạy một vòng quanh hình chữ nhật 3.0 m x 2.5 m. Đường này không góp phần chọn ra hệ số, và mọi lần rẽ đều về cùng một phía.

| Giá trị | Dung sai | Đo được |
| --- | --- | --- |
| Bánh xe chưa hiệu chỉnh, vị trí ở cuối | lệch hơn 0.40 m **[A]** | 0.94 đến 1.02 m |
| Hiệu chỉnh với 0.92 **[B]**, vị trí ở cuối | tối đa 0.15 m **[B]** | 0.004 đến 0.029 m; trên hai đường khác tới 0.065 m |
| Đã hiệu chỉnh, hướng ở cuối | tối đa 6° **[B]** | 0.5 đến 1.1°; trên hai đường khác tới 3.6° |

**Điều đã thay đổi.** Kế hoạch ban đầu ghi 0.93, 0.05 m và 1°. Các số đó được tính từ góc bánh xe đã ghi lại, trên chính lần chạy dùng để chọn 0.93. Khi controller chạy thật với 0.93, các lần chạy khác kết thúc lệch 0.12 đến 0.15 m và 4.4 đến 8.2°. Hệ số đúng phụ thuộc vào đường chạy, nên một hệ số không xóa được toàn bộ sai số. [Bản ghi thiết kế](/physic-ai-for-everyone/project/pai-bot-design/#what-the-odometry-showed) (tiếng Anh) có các kết quả đo.

**Bài tập.**

1. Chạy đường này theo chiều ngược lại. Dự đoán trước xem bánh xe sẽ đặt robot ở phía nào của điểm xuất phát.
2. Tìm lại hệ số, nhưng chỉ từ các lần quay tại chỗ. So sánh với 0.92 và giải thích chỗ khác nhau.

**Cần có** góc bánh xe và controller của bài 04, và các frame của bài 02.

## Bài 07: Hợp nhất cảm biến

**Mục tiêu.** Kết hợp hai cảm biến sai theo hai kiểu khác nhau. Giải thích covariance nói gì với bộ lọc, và vì sao bias tệ hơn nhiễu.

**Người học làm** cấu hình cho `ekf_node` của [`robot_localization`](https://docs.nav2.org/jazzy/configuration_and_development/first_time_robot_setup_guide/odom/setup_robot_localization/). Nó lấy vận tốc từ bánh xe và tốc độ quay từ gyroscope. Khi đó bộ lọc phát `odom` → `base_link`, còn controller thôi phát (`enable_odom_tf: false`). Người học cũng viết một node nhỏ sửa message của IMU: đặt -1 cho phần hướng không có, và trừ đi bias đo được khi robot đứng yên.

Gyroscope được thêm bias 0.01 rad/s **[A]**. Gazebo [chọn dấu của nó một cách ngẫu nhiên](https://github.com/gazebosim/gz-sensors/blob/gz-sensors8/src/GaussianNoiseModel.cc), nên không ai có thể ghi sẵn phần sửa vào file.

**Kiểm tra tự động.** Cùng đường chạy với bài 06. Các số dưới đây đo trên đường quanh cái hộp và hình trụ, khi controller chưa được hiệu chỉnh khoảng cách bánh xe. Bài 07 sẽ đo lại chúng, với 0.92 trong controller. Từ giờ đến lúc đó, các dung sai là mục tiêu.

| Giá trị | Dung sai | Đo được |
| --- | --- | --- |
| Không bias, vị trí ở cuối | tối đa 0.05 m **[A]** | 0.015 đến 0.016 m |
| Không bias, sai số hướng lớn nhất | tối đa 1° **[A]** | 0.2 đến 0.3° |
| Có bias, không loại bỏ: hướng ở cuối | lệch hơn 10° **[A]** | 17.2 đến 17.4° trong sáu lần chạy, 30.1° trong một lần |
| Có bias, được node loại bỏ | tối đa 2° **[A]** | chưa đo |

**Bài tập.**

1. Cho robot di chuyển trong lúc node còn đang đo bias. Phần sửa sai bao nhiêu, và làm sao node biết robot không đứng yên?
2. Ghi lại đường chạy một lần rồi cho bộ lọc chạy hai lần trên bản ghi. Hai kết quả có giống nhau không? Giải thích vì sao điều đó quan trọng với phép kiểm tra tự động.

**Cần có** odometry và covariance của nó từ bài 06, và IMU từ bài 05.

## Bài 08: SLAM

**Mục tiêu.** Giải thích làm sao robot vừa vẽ bản đồ vừa tìm được vị trí của mình trên đó, [occupancy grid](https://github.com/ros2/common_interfaces/blob/jazzy/nav_msgs/msg/OccupancyGrid.msg) lưu gì, và việc khép vòng (loop closure) làm gì.

**Người học làm** cấu hình và launch file cho [`slam_toolbox`](https://github.com/SteveMacenski/slam_toolbox/tree/jazzy), một node lái robot theo một đường cố định, và một chương trình so sánh bản đồ với file thế giới. Họ lưu bản đồ bằng `map_saver_cli`.

**Kiểm tra tự động.** Bản đồ được giữ nguyên chỗ; chúng tôi không dịch nó cho khớp hơn.

| Giá trị | Dung sai | Đo được (sáu bản đồ) |
| --- | --- | --- |
| Phần bề mặt nhìn thấy có ô bị chiếm trong vòng 0.10 m | ít nhất 95 % **[A]** | 100 % |
| Khoảng cách từ ô bị chiếm đến bề mặt thật, trung bình | tối đa 0.05 m, một ô **[A]** | 0.022 đến 0.030 m |
| Như trên, với 95 % số ô | tối đa 0.12 m **[A]** | 0.044 đến 0.090 m |
| Tâm của hộp và hình trụ, theo x và y | lệch tối đa 0.06 m **[A]** | tối đa 0.040 m |

Một bản đồ không có sai số, vẽ từ bản ghi thiết kế, có trung bình 0.024 m. Vậy với ô 0.05 m, trung bình khó mà tốt hơn nhiều.

**Bài tập.**

1. Vẽ lại bản đồ với một đường chỉ đi qua mặt trước của hộp. Dự đoán những ô nào vẫn chưa biết.
2. Đổi cỡ ô thành 0.10 m, rồi 0.02 m. So sánh sai số, cỡ file và mức tải.

**Cần có** lidar của bài 05 và odometry của bài 07.

## Bài 09: Định vị

**Mục tiêu.** Giải thích [bộ lọc hạt](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/others/configuring_amcl/) (particle filter): nhiều phỏng đoán, được so với lượt quét, và những phỏng đoán tốt thì sống sót. Phân biệt "bộ lọc chắc chắn" với "bộ lọc đúng".

**Người học làm** một launch file với map server, AMCL và một [lifecycle manager](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/configuring_lifecycle_manager/), và một chương trình so sánh vị trí trong `map` với vị trí thật.

**Kiểm tra tự động.** Cùng đường chạy, trên một bản đồ đã lưu.

| Giá trị | Dung sai | Đo được |
| --- | --- | --- |
| Sai số vị trí, trung bình | tối đa 0.20 m **[A]** | 0.08 đến 0.15 m (15 lần chạy) |
| Sai số vị trí, lớn nhất | tối đa 0.40 m **[A]** | 0.16 đến 0.30 m |
| Sai số hướng, lớn nhất, với odometry đã hợp nhất | tối đa 10° **[A]** | 2.3 đến 5.5° |
| Vị trí xuất phát bị cho sai 0.30 m: sai số sau khi chạy hết đường | chưa đặt | chưa đo |

**Bài tập.**

1. Cho AMCL một vị trí xuất phát sai, cách vị trí thật 0.30 m về một bên. Robot phải đi bao xa thì sai số mới nhỏ lại? Thử cả 1.0 m.
2. Đặt khối của bài 04 vào thế giới, nhưng không đưa vào bản đồ. Sai số vị trí thay đổi ra sao, và vì sao bộ lọc không hỏng?

**Cần có** bản đồ của bài 08.

## Bài 10: Một đích đến với Nav2

**Mục tiêu.** Kể tên các phần của Nav2 và việc của từng phần: [planner, controller và các costmap](https://docs.nav2.org/jazzy/getting_started/navigation_concepts/navigation_servers/). Gửi một đích đến từ chương trình và đánh giá kết quả bằng vị trí thật.

**Người học làm** cấu hình cho planner (NavFn) và controller ([Regulated Pure Pursuit](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/controller_plugins/configuring_regulated_pp/)), một launch file, và một chương trình gửi một đích đến nằm sau cái hộp.

**Kiểm tra tự động.** Xuất phát ở gốc tọa độ, đích ở x = 2.60 m, y = 0 m, nhìn sang trái **[A]**.

| Giá trị | Dung sai | Đo được (sáu lần đến đích với hình tròn) |
| --- | --- | --- |
| Nav2 báo thành công | có | có |
| Khoảng cách thật đến đích | tối đa 0.45 m **[A]** | 0.17 đến 0.33 m |
| Khoảng cách nhỏ nhất giữa robot và vật cản | ít nhất 0.05 m **[A]** | 0.12 đến 0.15 m |
| Thời gian mô phỏng | tối đa 30 s **[A]** | 9.1 đến 10.4 s |

Nav2 tự chấp nhận đã đến đích ở [0.25 m](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/controller_server/controller_server_plugins/simple_goal_checker/), đo theo vị trí mà nó tin. Sai số định vị cộng thêm vào đó. Vì vậy dung sai cho khoảng cách thật lớn hơn, và đây là điều chính cần học từ phép kiểm tra này.

**Hình dạng robot có ảnh hưởng.** `base_link` nằm trên trục bánh xe; thân robot kéo dài 0.23 m về phía sau trục nhưng chỉ 0.13 m về phía trước. NavFn tính đường cho một điểm. Khi costmap toàn cục dùng đường viền chính xác, đường đi của nó sát góc hộp đến mức một trong ba lần chạy bị kẹt. Bây giờ ở đó dùng một hình tròn bán kính 0.28 m **[A]**: khoảng cách từ trục đến góc sau của robot, 0.277 m, làm tròn lên. [Hướng dẫn tinh chỉnh](https://docs.nav2.org/jazzy/configuration_and_development/tuning_guide/) cho phép dùng hình tròn với loại planner này. Controller vẫn kiểm tra theo đường viền chính xác.

**Bài tập.**

1. Đưa đường viền chính xác trở lại costmap toàn cục. Gửi đích năm lần và so sánh các khoảng cách nhỏ nhất.
2. Thả khối của bài 04 vào đường đi sau khi robot đã xuất phát. Costmap nào thấy nó trước, và đường đi thay đổi thế nào?

**Cần có** phần định vị của bài 09.

## Bài 11: Behavior tree

**Mục tiêu.** Đọc được một [behavior tree](https://docs.nav2.org/jazzy/getting_started/navigation_concepts/behavior_trees/): sequence, fallback, và [các node mà Nav2 thêm vào](https://docs.nav2.org/jazzy/getting_started/nav2_behavior_trees/nav2_specific_nodes/nav2_specific_nodes/). Giải thích vì sao việc gỡ lỗi (recovery) nằm trong cây chứ không nằm trong planner.

**Người học làm** một cây của riêng mình dưới dạng file XML. Nó theo [cây chuẩn](https://docs.nav2.org/jazzy/getting_started/nav2_behavior_trees/trees/nav_to_pose_recovery/), nhưng chờ trước khi lùi lại. Một chương trình cho robot đi lần lượt đến hai đích.

**Kiểm tra tự động.** Một khối chặn đường, và được lấy đi sau một lúc.

| Giá trị | Dung sai | Đo được |
| --- | --- | --- |
| Đến cả hai đích, đúng thứ tự | có | chưa đo |
| Có ít nhất một lần recovery | có | chưa đo |
| Khoảng cách nhỏ nhất giữa robot và vật cản | ít nhất 0.05 m **[A]** | chưa đo |

Chúng tôi chưa chạy cây nào của riêng mình. Cây chuẩn đã chạy ở mọi đích đến trong lần kiểm tra. Ở lần bị kẹt, nó thử lần lượt các cách recovery rồi bỏ cuộc, đúng như thiết kế.

**Bài tập.**

1. Bỏ nhánh recovery. Chặn đường và so sánh những gì chương trình báo.
2. Thêm đích thứ ba và một quy tắc: sau một đích thất bại thì về nhà.

**Cần có** đích đến của bài 10.

## Kết quả đo

Đo ngày 2026-12-28, trong container có hai nhân xử lý và tối đa 3 GB bộ nhớ, không có card đồ họa. Bảng có mọi lần chạy của từng loạt. Chương trình đo chưa nằm trong repo. Đường chạy dài khoảng 8 m, đi một vòng quanh cái hộp và hình trụ.

**Odometry trên đường chạy.** Sai số ở cuối:

| Nguồn | Vị trí, ba lần chạy | Hướng, ba lần chạy |
| --- | --- | --- |
| Bánh xe | 0.666, 0.667, 0.670 m | 18.8, 18.9, 18.9° |
| Vận tốc từ bánh xe, tốc độ quay từ gyroscope | 0.015, 0.015, 0.016 m | 0.06, 0.02, 0.05° |

**Vị trí trong bản đồ.** "Bánh xe" và "hợp nhất" cho biết odometry nào nằm bên dưới. Mỗi loạt ba lần chạy:

| Loạt | Sai số vị trí, trung bình | Sai số vị trí, lớn nhất | Sai số hướng, lớn nhất |
| --- | --- | --- | --- |
| SLAM, bánh xe | 0.037, 0.033, 0.025 m | 0.088, 0.091, 0.060 m | 5.0, 5.6, 5.7° |
| SLAM, hợp nhất | 0.050, 0.035, 0.038 m | 0.134, 0.090, 0.093 m | 0.9, 0.6, 0.8° |
| AMCL, bánh xe, bản đồ SLAM đầu tiên | 0.078, 0.104, 0.087 m | 0.156, 0.210, 0.191 m | 8.5, 7.7, 4.1° |
| AMCL, hợp nhất, bản đồ SLAM đầu tiên | 0.114, 0.139, 0.113 m | 0.224, 0.300, 0.220 m | 3.1, 4.9, 2.3° |
| AMCL, hợp nhất, bản đồ SLAM hợp nhất đầu tiên | 0.136, 0.139, 0.110 m | 0.284, 0.290, 0.214 m | 4.3, 5.5, 4.6° |
| AMCL, bánh xe, bản đồ không sai số | 0.123, 0.114, 0.131 m | 0.205, 0.210, 0.241 m | 8.4, 7.1, 6.2° |
| AMCL, hợp nhất, bản đồ không sai số | 0.137, 0.153, 0.149 m | 0.265, 0.288, 0.275 m | 4.7, 3.7, 5.1° |
| AMCL, hợp nhất, bản đồ SLAM đầu tiên, 360 tia thay vì 60 | 0.110, 0.108, 0.189 m | 0.203, 0.242, 0.454 m | 4.8, 3.4, 5.1° |

Odometry tốt hơn làm sai số hướng giảm rõ, nhưng không làm vị trí tốt lên. **AMCL kém chính xác hơn chúng tôi nghĩ.** Trên đường chạy ngắn này, riêng odometry đã hợp nhất chỉ lệch tối đa 0.016 m, còn AMCL chạy trên nó lệch đến 0.30 m. Bản đồ không sai số không giúp được, thêm tia cũng không. Chúng tôi chưa biết nguyên nhân. Một ý cần thử ở bài 09: thế giới này chỉ có ba vật cản, nên phần lớn các tia không gặp gì và bộ lọc có ít thứ để so sánh. Vì vậy dung sai của bài 09 được để rộng.

Với bias 0.01 rad/s, hướng lệch 17° sau khoảng 30 s, đúng như phép nhân cho thấy. Một trong bảy lần chạy kết thúc ở 30°, và chúng tôi chưa biết vì sao.

**Một đích đến sau cái hộp:**

| Loạt | Đến đích | Khoảng cách thật đến đích | Khoảng cách nhỏ nhất đến vật cản | Thời gian mô phỏng | Thời gian thật |
| --- | --- | --- | --- | --- | --- |
| Bánh xe, đường viền chính xác | **không**, có, có | 0.45, 0.21, 0.21 m | 0.023, 0.088, 0.110 m | 24.5, 9.6, 9.5 s | 46, 20, 20 s |
| Bánh xe, hình tròn | có, có, có | 0.18, 0.18, 0.18 m | 0.130, 0.136, 0.137 m | 9.9, 9.5, 9.6 s | 21, 19, 18 s |
| Hợp nhất, hình tròn | có, có, **không khởi động được**, có | 0.20, 0.33, -, 0.17 m | 0.151, 0.131, -, 0.119 m | 9.4, 9.1, -, 10.4 s | 25, 21, -, 24 s |

Không lần nào robot chạm vật cản.

**Hai việc bị lỗi khi máy tải nặng.** Các bài học phải phòng cả hai:

- `map_saver_cli` bỏ cuộc một lần trong sáu bản đồ. Nó chờ bản đồ [2 s](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/map_server/configuring_map_saver/), và như vậy là quá ngắn. Với 20 s, cả ba lần sau đều được.
- Một lần khởi động Nav2 bị treo. Câu trả lời của AMCL cho lifecycle manager bị mất, và manager cứ chờ mãi. Bài học phải giới hạn thời gian chờ này rồi khởi động lại.

**Mức tải.** Đỉnh của cả container, gồm cả mô phỏng:

| Phép kiểm tra | Bộ nhớ, đỉnh | Bộ xử lý | Tốc độ mô phỏng | Thời gian một lần kiểm tra |
| --- | --- | --- | --- | --- |
| Odometry | 0.90 GiB ở lần đầu, sau đó 0.70 GiB | 2.0 nhân, toàn bộ phần được dùng | 0.71 đến 0.85 thời gian thật | 42 đến 54 s |
| SLAM | 0.70 GiB | 2.0 nhân | 0.61 đến 0.82 | 53 đến 70 s |
| AMCL | 0.70 GiB | 2.0 nhân | 0.61 đến 0.77 | 49 đến 64 s |
| Nav2 | 0.70 GiB | 2.0 nhân | 0.37 đến 0.53 | 33 đến 62 s |

Ở mọi phép kiểm tra, bộ xử lý là giới hạn, kể cả khi không có SLAM hay Nav2. Vì vậy các con số không cho biết riêng các chương trình mới cần bao nhiêu. Lúc đó trên cùng máy còn có việc khác đang chạy.

## Các gói trong image

Image phát triển có thêm `slam_toolbox` và mười phần của Nav2: `nav2_amcl`, `nav2_behaviors`, `nav2_bt_navigator`, `nav2_controller`, `nav2_lifecycle_manager`, `nav2_map_server`, `nav2_navfn_planner`, `nav2_planner`, `nav2_regulated_pure_pursuit_controller` và `nav2_simple_commander`.

| Lựa chọn | Dung lượng đĩa thêm |
| --- | --- |
| Các gói này, cài thêm lên image cũ | 0.31 GB, đo được |
| `nav2_bringup` và `slam_toolbox` thay vào đó | 0.53 GB, theo `apt` báo |

Cả image tăng từ 5.30 lên 6.04 GB (khi nén: 1.16 lên 1.32 GB). Một phần không phải do các gói mới: lần build mới cũng lấy phiên bản mới hơn của mọi gói khác.

Chúng tôi không dùng `nav2_bringup`, vì nó còn cài các robot, planner và controller khác mà khóa học không dùng. Thay vào đó các bài tự viết launch file.

## Thời gian trong CI

`ci-ros` dừng sau 60 phút. Lần chạy gần nhất trên `main` mất 4.4 phút. Sau những lần đổi image trước đây, một lần chạy mất 5 đến 8.5 phút. Thêm sáu bài, mỗi bài một phép kiểm tra khoảng một phút, và chừng đó nữa trong `just test`, sẽ thêm khoảng 12 phút. Đây là ước tính, không phải số đo.

## Ngoài phạm vi

- Con số mới cho thân robot.
- Camera và độ sâu. Chúng thuộc giai đoạn 3.
- Các planner và controller khác, và việc tự vào trạm sạc (docking).
