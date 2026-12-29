# <span style="color:#3b82f6">Kết quả Phát hiện Đối tượng Thực tế (Ảnh & Video — YOLO11n)</span>

Tài liệu này tổng hợp riêng các tệp ảnh và video đầu ra sau khi xử lý trực tiếp bằng phần mềm Web Phát hiện Đối tượng YOLO (`YOLO11n` — `ONNX Runtime` / `Ultralytics PyTorch`, ngưỡng mặc định `confidence = 0.25`) kèm ảnh chụp giao diện thực tế trên môi trường Cục bộ, Docker Compose và Render Cloud HTTPS.

---

## <span style="color:#3b82f6">1. Kết quả nhận diện ảnh tĩnh</span>

### <span style="color:#3b82f6">1.1. Ảnh mẫu chuẩn mang MSSV (`20233723_test.jpg`)</span>

– <span style="color:#3b82f6">Tệp đầu ra đã vẽ khung:</span> [20233723_test_detected.jpg](results/20233723_test_detected.jpg) (`271 KB`, kích thước `810 × 1080`).
– <span style="color:#3b82f6">Thông số xử lý (`ONNX Runtime` CPU):</span> Thời gian suy luận `90.95 ms` trên máy cục bộ (`66.25 ms` với PyTorch cục bộ, `797.76 ms` trên Render Cloud Free).
– <span style="color:#3b82f6">Kết quả phát hiện (`5` đối tượng):</span> `1 bus` (`93.9%`) và `4 person` (`90.2%`, `84.9%`, `83.3%`, `39.9%`).

![Ảnh kết quả 20233723_test_detected.jpg](results/20233723_test_detected.jpg)

![Giao diện Web cục bộ nhận diện 20233723_test.jpg](../network/screenshots/ui_image_result.png)

### <span style="color:#3b82f6">1.2. Ảnh giao thông đường phố Việt Nam (`vietnam_street.jpg` — Chạy trên Render Cloud HTTPS)</span>

– <span style="color:#3b82f6">Tệp đầu ra đã vẽ khung:</span> [vietnam_street_detected.jpg](results/vietnam_street_detected.jpg) (`394 KB`, kích thước `1460 × 908`).
– <span style="color:#3b82f6">Thông số xử lý:</span> Thời gian suy luận `90.45 ms` trên máy cục bộ (`ONNX Runtime`) và `893.12 ms` trực tiếp trên Render Cloud HTTPS (`https://yolo-mmt-frontend-20233723.onrender.com`).
– <span style="color:#3b82f6">Kết quả phát hiện (`6` đối tượng):</span> `5 person` (`91.6%`, `87.8%`, `86.5%`, `83.9%`, `74.7%`) và `1 chair` (`31.6%`).
– <span style="color:#3b82f6">Ghi chú giới hạn mô hình:</span> Mô hình `YOLO11n` tiền huấn luyện trên 80 lớp COCO nhận diện chính xác nhóm người đi bộ và ghế, nhưng không nhận diện hai biển báo cấm dừng/đỗ của Việt Nam do nằm ngoài tập nhãn COCO.

![Ảnh kết quả vietnam_street_detected.jpg](results/vietnam_street_detected.jpg)

![Giao diện Render Cloud HTTPS nhận diện vietnam_street.jpg](../network/screenshots/cloud_ui_vietnam_street.png)

---

## <span style="color:#3b82f6">2. Kết quả nhận diện video ngắn (MP4 H.264)</span>

### <span style="color:#3b82f6">2.1. Video giao thông đường phố (`video_yolo_detected.mp4`)</span>

– <span style="color:#3b82f6">Tệp video H.264 đầu ra (phát trực tiếp):</span> [video_yolo_detected.mp4](results/video_yolo_detected.mp4) (`1.2 MB`, mã hóa `libx264 / yuv420p / +faststart`).
– <span style="color:#3b82f6">Thông số đầu vào:</span> `video_yolo_input.mp4`, dung lượng `7.75 MB`, độ phân giải gốc `1920 × 1080`, `25 fps`, thời lượng `15.72s` (nằm trong giới hạn `≤ 20 MB`, `≤ 20s`).
– <span style="color:#3b82f6">Kết quả xử lý trên nhánh `ONNX Runtime` (`5 fps`):</span> Thu gọn về `640 × 360`, xử lý `79` khung hình trong `7.35s` với tổng cộng `465` lượt phát hiện trên `13` lớp đối tượng (`person`: `266` lượt TB `64.9%`, `truck`: `63` lượt TB `73.8%`, `fire hydrant`: `58` lượt TB `70.5%`, `car`: `52` lượt TB `74.5%`, `bicycle`: `10` lượt TB `66.7%`, `handbag`: `7`, `skateboard`: `3`, cùng các lớp `motorcycle`, `traffic light`, `bus`, `backpack`, `chair`, `train`).
– <span style="color:#3b82f6">Kết quả trên giao diện Web Docker (`PyTorch`, `12.5 fps`):</span> Xử lý `197` khung hình trong `9.94s`, phát trực tiếp H.264 kèm bảng thống kê `14` lớp đối tượng (`person`: `748` lượt TB `60.7%`, `truck`: `170` lượt TB `69.7%`, `fire hydrant`: `145` lượt TB `72.5%`, `car`: `137` lượt TB `73.8%`, `bicycle`: `29` lượt TB `59.0%`, ...).

![Giao diện Web thực tế nhận diện video video_yolo_input.mp4](../network/screenshots/ui_video_yolo_real.png)

---

## <span style="color:#3b82f6">3. Danh mục tệp kết quả lưu trong thư mục `docs/`</span>

– [docs/YOLO_Object_Detection_20233723.docx](YOLO_Object_Detection_20233723.docx): Báo cáo kỹ thuật hoàn chỉnh (`34` trang A4, `7.2 MB`).
– [docs/detection-results.md](detection-results.md): Tệp tổng hợp kết quả nhận diện ảnh và video (tệp hiện tại).
– [docs/results/20233723_test_detected.jpg](results/20233723_test_detected.jpg): Ảnh kết quả nhận diện `20233723_test.jpg` (`271 KB`).
– [docs/results/vietnam_street_detected.jpg](results/vietnam_street_detected.jpg): Ảnh kết quả nhận diện `vietnam_street.jpg` (`394 KB`).
– [docs/results/video_yolo_detected.mp4](results/video_yolo_detected.mp4): Video kết quả nhận diện H.264 phát trực tiếp (`1.2 MB`, `15.72s`).
