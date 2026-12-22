# AGENTS.md — Project MMT (Ứng dụng web phát hiện đối tượng YOLO — Từ Code đến Cloud)

Dự án thuộc học phần <span style="color:#3b82f6">Mạng máy tính</span> (GV: TS. Phùng Kiều Hà): xây dựng ứng dụng web phát hiện đối tượng trong ảnh và video ngắn bằng `FastAPI` + `Ultralytics YOLO` (`yolo11n.pt`) và `React + Vite`, đóng gói bằng `Docker Compose` + `nginx` reverse proxy, triển khai HTTPS lên `Render`, và hoàn thiện bằng chứng phân tích mạng cho 15 câu hỏi mạng kèm 2 file bắt gói `.pcapng`.

## 1. Phân cấp quy tắc bắt buộc

- <span style="color:#3b82f6">Quy tắc tầng 1 (Cao nhất — từ đề bài PDF):</span> Tuân thủ tuyệt đối mọi yêu cầu, giới hạn phạm vi và tiêu chí nghiệm thu trong `Mini project Ứng dụng web phát hiện đối tượng YOLO-từ code đến cloud-toStudents.pdf`:
  - Không làm đăng nhập, cơ sở dữ liệu, hàng đợi, Kubernetes, GPU hay CI/CD bắt buộc; ưu tiên luồng xử lý ảnh thật ổn định.
  - Mô hình YOLO nano/small đã huấn luyện sẵn (`yolo11n.pt`), nạp đúng 1 lần khi khởi động; luôn hiển thị độ tin cậy và nêu rõ giới hạn mô hình.
  - Không commit secret, `.env`, `.venv`, `node_modules` hay file kết quả sinh ra.
  - CORS chỉ mở đúng origin của frontend, tuyệt đối không dùng `*`.
  - Tên file ảnh upload trong cả `network/week2.pcapng` và `network/week3.pcapng` bắt buộc chứa <span style="color:#3b82f6">Mã số sinh viên</span> (ví dụ `<MSSV>_test.jpg`).
  - Ghi rõ việc sử dụng công cụ AI trong `README.md`.
- <span style="color:#3b82f6">Quy tắc tầng 2 (Kế thừa từ workspace Thuctap):</span>
  - <span style="color:#3b82f6">Đầu và cuối phiên:</span> Luôn đọc `AGENTS.md` và `PROCESS.md` trước khi làm; cuối phiên cập nhật `PROCESS.md` ngắn gọn, đầy đủ bằng tiếng Việt.
  - <span style="color:#3b82f6">Quy tắc trình bày & Highlight:</span> Các file nội bộ (`AGENTS.md`, `PROCESS.md`, `docs/`) viết bằng Markdown chuẩn, tiếng Việt tự nhiên, bỏ in đậm bằng dấu sao và highlight ý chính bằng `<span style="color:#3b82f6">...</span>`, dùng `` `code` `` cho lệnh/đường dẫn/IP/thành phần. Riêng file nộp giảng viên trên GitHub (`README.md`, `NETWORK.md`) dùng Markdown chuẩn của GitHub (`**in đậm**`, bảng, Mermaid) để hiển thị rõ trên web GitHub.
  - <span style="color:#3b82f6">Quy tắc Git commit:</span> Tách commit gọn theo từng file (hoặc nhóm nhỏ độc lập); thông điệp commit ngắn gọn, dễ hiểu; nhánh chính là `main`.
  - <span style="color:#3b82f6">Lỗi và kinh nghiệm (`error-to-rule`):</span> Mỗi khi gặp lỗi hoặc rút ra kinh nghiệm thực tế, sau khi khắc phục phải ghi ngay thành 1 quy tắc ngắn (1–2 dòng) vào đúng tầng `AGENTS.md` tương ứng.
  - <span style="color:#3b82f6">Definition of Done:</span> Mỗi pha chỉ hoàn tất khi chạy kiểm thử thực tế (`pytest`, `npm run build`, `docker compose`, kiểm tra mạng/gói tin) đạt sạch và đã cập nhật `PROCESS.md`.

## 2. Bản đồ thư mục dự án

| Thư mục / File | Vai trò chính |
| :--- | :--- |
| `backend/` | API `FastAPI` + `Ultralytics YOLO` (`yolo11n.pt`), kiểm tra đầu vào, `Dockerfile`, bộ test `pytest`. |
| `frontend/` | Giao diện `React + Vite` (CSS thuần), cấu hình `nginx.conf` reverse proxy và `Dockerfile` multi-stage. |
| `compose.yaml` | Chạy `frontend` (mở cổng `8080:80`) và `backend` (chỉ nội bộ, có health check) trên cùng mạng bridge Docker. |
| `network/` | Chứa `week2.pcapng`, `week3.pcapng` đã lọc và ảnh/output bằng chứng cho `NETWORK.md`. |
| `docs/` | Ghi chú học tập, kịch bản demo 10 phút (`demo-guide.md`) và phần tự đánh giá cá nhân (`self-evaluation.md`). |
| `README.md` | Tài liệu nộp chính trên GitHub: kiến trúc, hướng dẫn chạy cục bộ/Docker/Render, API, giới hạn, rollback, AI disclosure. |
| `NETWORK.md` | Câu trả lời kèm bằng chứng thật cho 15 câu hỏi mạng của 3 pha. |
| `PROCESS.md` | Theo dõi tiến độ tổng thể, trạng thái kiểm thử và checklist nghiệm thu qua từng phiên. |

## 3. Lưu ý lỗi thực tế & Kinh nghiệm (Tích lũy liên tục)

- <span style="color:#3b82f6">Python hệ thống Ubuntu 26.04 là 3.14:</span> Dùng `uv` tạo venv `Python 3.11` cho `backend/.venv` (và `python:3.11-slim` trong Docker) để có đủ wheel biên dịch sẵn cho `torch`, `ultralytics` và `opencv-python-headless`.
- <span style="color:#3b82f6">Giới hạn 512 MB RAM của Render Free:</span> Dùng `PyTorch CPU-only`, tải sẵn `yolo11n.pt` vào Docker image, chạy 1 worker `uvicorn`, đặt `torch.set_num_threads(1)` và kiểm thử container với `--memory=512m` ngay từ Pha 2.
- <span style="color:#3b82f6">Xung đột OpenCV của Ultralytics trong Docker:</span> `ultralytics` kéo theo `opencv-python` (nặng 75 MB, phụ thuộc X11/GL); cần `pip uninstall -y opencv-python` rồi giữ duy nhất `opencv-python-headless` trong `backend/Dockerfile`.
- <span style="color:#3b82f6">Ubuntu AppArmor chặn `tshark`/`tcpdump` trên `/run/media/...`:</span> Luôn ghi và lọc file `.pcapng` trong `/tmp/` rồi `cp` sang `network/` thay vì truyền trực tiếp đường dẫn dưới `/run/media/...` cho `tshark`.
- <span style="color:#3b82f6">Chống OOM 512 MB trên host nhiều nhân của Render:</span> PyTorch `oneDNN` trên CPU máy chủ AVX-512 có thể bật đỉnh RAM vượt `512 MB` ngay ở `predict()` đầu tiên; dùng `Dockerfile` multi-stage export `yolo11n.pt` (Ultralytics) sang `yolo11n.onnx` và chạy bằng `onnxruntime` (1 luồng) kết hợp `ffmpeg -threads 1 -x264-params threads=1:lookahead-threads=1:rc-lookahead=10:sync-lookahead=0` giúp giữ đỉnh RAM ~260 MB.

## 4. Kỹ năng nội bộ (`.agents/skills/`)

- `error-to-rule`: Chuyển ngay lỗi thực tế và bài học mới thành quy tắc 1–2 dòng trong `AGENTS.md`.
- `study-and-explain`: Giải thích kiến thức mạng (DNS, TCP, TLS, HTTP, CORS, NAT/PAT) gắn với output thật để chuẩn bị demo 10 phút.
