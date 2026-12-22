# Tiến trình toàn bộ dự án (PROCESS.md)

> File này lưu trữ <span style="color:#3b82f6">tiến trình tổng thể của mini project Mạng máy tính</span> từ đầu đến hiện tại. Đầu mỗi phiên đọc file này để nắm trạng thái mới nhất; cuối mỗi phiên cập nhật ngắn gọn, đầy đủ bằng tiếng Việt.

---

## 1. Trạng thái hiện tại

- <span style="color:#3b82f6">Giai đoạn đang thực hiện:</span> Pha 0 — Thiết lập môi trường Ubuntu 26.04, chuẩn hóa nhánh `main` và khởi tạo khung quy tắc dự án.
- <span style="color:#3b82f6">Kho lưu trữ GitHub:</span> `git@github.com:VuongTrann101/Project-MMT.git`.
- <span style="color:#3b82f6">Quyết định kỹ thuật đã chốt:</span> `yolo11n.pt` (CPU-only), ảnh ≤ `5 MB` trả base64, video MP4 ≤ `10 MB` / ≤ `10s` / cạnh tối đa `640px` xuất H.264 qua URL tạm tự dọn theo TTL; Frontend React + Vite CSS thuần; Cloud Render Free (nhánh `main`).

---

## 2. Lộ trình và tiến trình theo 4 pha

### Pha 0 — Môi trường, nhánh Git & Quy tắc dự án
- [x] Khởi tạo `AGENTS.md`, `PROCESS.md`, `.gitignore`, `.env.example` và 2 skill nội bộ trong `.agents/skills/`.
- [ ] Cài đặt công cụ cục bộ trên Ubuntu 26.04 (`curl`, `ffmpeg`, `tshark`, `docker`, `docker compose`, `Node LTS`, `uv` + Python `3.11`).
- [ ] Chuyển nhánh chính từ `master` sang `main` và đẩy lên GitHub.

### Pha 1 — Web App YOLO (Backend FastAPI + Frontend React) & Tuần 1
- [ ] Xây dựng `backend/` (`GET /health`, `POST /api/detect/image`, `POST /api/detect/video`, `GET /api/results/{id}`, CORS chặt, kiểm tra magic bytes & dung lượng).
- [ ] Viết và chạy pass bộ test `pytest` (tối thiểu 3 test bắt buộc + test mở rộng).
- [ ] Xây dựng `frontend/` (React + Vite CSS thuần: tab Ảnh/Video, preview, slider confidence, loading, báo lỗi, hiển thị kết quả và lưu ý giới hạn).
- [ ] Thu thập bằng chứng thật và viết `NETWORK.md` Phần Tuần 1 (4 câu hỏi mạng).

### Pha 2 — Docker, Docker Compose, nginx & Tuần 2
- [ ] Viết `backend/Dockerfile`, `frontend/Dockerfile` (multi-stage), `frontend/nginx.conf`, `compose.yaml` và `.dockerignore`.
- [ ] Kiểm chứng chạy 1 lệnh `docker compose up --build`, xác nhận `healthy`, chỉ mở cổng `8080:80` và kiểm thử giới hạn `--memory=512m`.
- [ ] Bắt gói trên bridge Docker (`br-<id>`) với ảnh `<MSSV>_test.jpg`, lọc thành `network/week2.pcapng` và hoàn thiện `NETWORK.md` Phần Tuần 2 (5 câu hỏi mạng).

### Pha 3 — Triển khai Cloud Render, Tuần 3 & Hoàn thiện nộp bài
- [ ] Triển khai Backend (Render Web Service Docker) và Frontend (Render Static Site) từ nhánh `main`.
- [ ] Kiểm chứng ảnh & video ngắn công khai trên HTTPS, thu thập `dig`, `curl -v`, `curl -w` (cold start vs warm), preflight CORS và lỗi vượt giới hạn.
- [ ] Bắt gói thực tế khi upload `<MSSV>_test.jpg` lên Cloud, lọc thành `network/week3.pcapng` và hoàn thiện `NETWORK.md` Phần Tuần 3 (6 câu hỏi mạng).
- [ ] Hoàn thiện `README.md` (sơ đồ kiến trúc đủ giao thức/cổng, rollback, giới hạn, AI disclosure, ảnh chụp), `docs/demo-guide.md` và `docs/self-evaluation.md`.
