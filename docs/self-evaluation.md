# Phần tự đánh giá cá nhân (Self-Evaluation)

- <span style="color:#3b82f6">Sinh viên thực hiện:</span> Trần Văn Vượng — `MSSV: 20233723`
- <span style="color:#3b82f6">Học phần:</span> Mạng máy tính (GV: TS. Phùng Kiều Hà)
- <span style="color:#3b82f6">Hình thức thực hiện:</span> Cá nhân (đảm nhiệm toàn bộ 3 pha từ code, đóng gói Docker, triển khai Cloud đến bắt gói và phân tích mạng).

---

## 1. Những công việc đã trực tiếp thực hiện

- <span style="color:#3b82f6">Xây dựng Backend & Tích hợp YOLO (Pha 1):</span> Thiết kế API `FastAPI` với `GET /health`, `POST /api/detect/image`, `POST /api/detect/video` và `GET /api/results/{result_id}`. Đảm bảo mô hình `yolo11n.pt` chỉ nạp 1 lần qua `lifespan`, kiểm tra chặt file đầu vào bằng magic bytes (`415`) và giới hạn dung lượng theo chunk (`413`), xử lý video ngắn tối đa `20s` xuất H.264 phát trực tiếp trên trình duyệt, bật CORS chặt theo danh sách origin và vượt qua toàn bộ `8/8` bài test tự động `pytest`.
- <span style="color:#3b82f6">Xây dựng Frontend React + Vite (Pha 1):</span> Hoàn thiện giao diện tối giản, sạch, hỗ trợ chọn & xem trước ảnh/video, chỉnh ngưỡng độ tin cậy, hiển thị trạng thái đang xử lý, thông báo mã lỗi HTTP cụ thể và bảng kết quả kèm độ tin cậy.
- <span style="color:#3b82f6">Đóng gói Docker & Reverse Proxy (Pha 2):</span> Viết `backend/Dockerfile` (tận dụng cache, user không phải root, tối ưu bỏ `opencv-python` thừa, tải sẵn `yolo11n.pt`), `frontend/Dockerfile` multi-stage với `nginx` chuyển tiếp `/api/` sang `http://backend:8000` và `compose.yaml` chỉ publish cổng `8080:80` kèm health check.
- <span style="color:#3b82f6">Triển khai Cloud & Phân tích mạng (Pha 3):</span> Triển khai hệ thống lên `Render` từ nhánh `main`, thực nghiệm trực tiếp các lệnh `curl`, `ss`, `dig`, `iptables`, `docker network inspect`, bắt và lọc 2 file `network/week2.pcapng` và `network/week3.pcapng` dùng ảnh mang MSSV `20233723_test.jpg`, đồng thời hoàn thiện toàn bộ 15 câu hỏi trong `NETWORK.md` và tài liệu `README.md`.

## 2. Những kiến thức Mạng máy tính đã học và hiểu sâu hơn

- <span style="color:#3b82f6">Tầng Ứng dụng & Cơ chế trình duyệt:</span> Hiểu rõ cấu trúc `multipart/form-data` kèm `boundary`, ý nghĩa các mã lỗi `400`/`413`/`415`, và đặc biệt là bản chất <span style="color:#3b82f6">Same-Origin Policy / CORS</span> — thấy tận mắt server vẫn trả `HTTP 200 OK` nhưng trình duyệt vẫn chặn kết quả nếu thiếu `Access-Control-Allow-Origin`, cũng như lý do reverse proxy `nginx` giải quyết triệt để lỗi CORS ở cục bộ nhưng lên Cloud tách 2 tên miền lại bắt buộc phải cấu hình CORS và xử lý preflight `OPTIONS`.
- <span style="color:#3b82f6">Mạng ảo Docker (L2/L3/NAT/DNS):</span> Nắm vững cách mạng `bridge` cấp dải IP private RFC 1918, cách DNS nội bộ `127.0.0.11` phân giải tên service `backend`, sự cô lập network namespace khiến `localhost:8000` trong container frontend không chạm tới backend, và cách Docker tạo luật `DNAT` trong `iptables` để ánh xạ cổng `8080 -> 80`.
- <span style="color:#3b82f6">Mạng Internet & Bảo mật TLS 1.3 trên Cloud:</span> Phân biệt được địa chỉ IP biên (edge proxy) của Render với container nội bộ qua `dig`, đọc hiểu bắt tay `TCP + TLS 1.3` (2 RTT), nhận diện `SNI` trong `ClientHello` và so sánh trực tiếp giữa gói tin rõ (plaintext) trong `week2.pcapng` với lưu lượng đã mã hóa trong `week3.pcapng`, đồng thời đo đạc được ảnh hưởng của khởi động nguội (cold start) lên giai đoạn chờ phản hồi máy chủ (TTFB).
