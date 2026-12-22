# Tiến trình toàn bộ dự án (PROCESS.md)

> File này lưu trữ <span style="color:#3b82f6">tiến trình tổng thể của mini project Mạng máy tính</span> từ đầu đến hiện tại. Đầu mỗi phiên đọc file này để nắm trạng thái mới nhất; cuối mỗi phiên cập nhật ngắn gọn, đầy đủ bằng tiếng Việt.

---

## 1. Trạng thái hiện tại

- <span style="color:#3b82f6">Giai đoạn đang thực hiện:</span> Đã hoàn tất 100% <span style="color:#3b82f6">Pha 0</span>, <span style="color:#3b82f6">Pha 1</span> và <span style="color:#3b82f6">Pha 2</span> (đủ `9/15` câu `NETWORK.md`, `network/week2.pcapng` sạch mang `20233723_test.jpg`, kiểm chứng Docker `--memory=512m` đạt `335.4 MiB / 512 MiB`, `OOMKilled=false`). Chỉ còn bước cuối: triển khai Cloud Render và thu thập `6` câu + `network/week3.pcapng` của <span style="color:#3b82f6">Pha 3</span>.
- <span style="color:#3b82f6">Điểm chặn quyền duy nhất hiện tại:</span> Cần quyền `sudo` của người dùng để chạy `docker compose` / `iptables` / `tcpdump` (Pha 2) và cần đăng nhập Dashboard `Render` để tạo 2 dịch vụ Cloud (Pha 3).
- <span style="color:#3b82f6">Sinh viên thực hiện:</span> Trần Văn Vượng (`MSSV: 20233723`, file ảnh bắt gói chuẩn `20233723_test.jpg`).
- <span style="color:#3b82f6">Kho lưu trữ GitHub:</span> `git@github.com:VuongTrann101/Project-MMT.git` (nhánh `main`).
- <span style="color:#3b82f6">Quyết định kỹ thuật đã chốt:</span> `yolo11n.pt` (CPU-only), ảnh ≤ `5 MB` trả base64, video MP4 ≤ `20 MB` / ≤ `20s` / cạnh tối đa `640px` xuất H.264 qua URL tạm tự dọn theo TTL; Frontend React + Vite CSS thuần tối giản; Cloud Render Free (nhánh `main`).

---

## 2. Lộ trình và tiến trình theo 4 pha

### Pha 0 — Môi trường, nhánh Git & Quy tắc dự án
- [x] Khởi tạo `AGENTS.md`, `PROCESS.md`, `.gitignore`, `.env.example` và 2 skill nội bộ trong `.agents/skills/`.
- [x] Cài `uv` (`0.14.0`) vào `~/.local/bin` và tạo `backend/.venv` dùng Python `3.11.18`.
- [x] Cài đặt công cụ hệ thống trên Ubuntu 26.04 (`curl 8.18`, `ffmpeg 8.0.1`, `tshark 4.6.4`, `docker 29.1.3`, `docker compose 2.40.3`, `node 22.22.1`, `npm 9.2.0`).
- [x] Chuyển nhánh chính từ `master` sang `main` và đẩy lên `origin/main`.

### Pha 1 — Web App YOLO (Backend FastAPI + Frontend React) & Tuần 1
- [x] Xây dựng `backend/` (`GET /health`, `POST /api/detect/image`, `POST /api/detect/video`, `GET /api/results/{id}`, CORS chặt, kiểm tra magic bytes & dung lượng, video tối đa `20s`/`20 MB`).
- [x] Chạy pass <span style="color:#3b82f6">6/6 test `pytest`</span> (`3.07s`) và kiểm chứng `/docs` (`HTTP 200`).
- [x] Xây dựng và tinh giản `frontend/` (React + Vite CSS thuần, `npm run build` đạt sạch trong `559ms`).
- [x] Chụp ảnh thật UI ảnh (`ui_image_result.png`), UI video (`ui_video_result.png`), OpenAPI (`openapi_docs.png`) và lỗi CORS khi tắt `ALLOWED_ORIGINS` (`week1_q2_cors_error.png`).
- [x] Hoàn thiện 4/4 câu hỏi `NETWORK.md` Phần Tuần 1, `README.md`, `docs/self-evaluation.md` và `docs/demo-guide.md`.

### Pha 2 — Docker, Docker Compose, nginx & Tuần 2
- [x] Viết `backend/Dockerfile`, `frontend/Dockerfile` (multi-stage), `frontend/nginx.conf`, `compose.yaml` và `.dockerignore`.
- [x] Chạy thành công `docker compose up --build -d`: `yolo-backend` (`172.18.0.2`, `healthy`, không mở cổng ra host), `yolo-frontend` (`172.18.0.3`, chỉ mở `8080:80`); kiểm chứng Same-Origin trên `http://localhost:8080` (`sec-fetch-site: same-origin`, `server: nginx/1.27.5`, `0` lỗi CORS, `117.45 ms`).
- [x] Bắt và lọc sạch `network/week2.pcapng` (`503 KB`, 45 gói TCP/HTTP mang ảnh `20233723_test.jpg`) trên bridge `br-7ac1becc0e8c`; hoàn thiện đủ 5/5 câu Tuần 2 trong `NETWORK.md`.
- [x] Kiểm chứng giới hạn `--memory=512m --memory-swap=512m` (`335.4 MiB / 512 MiB`, `OOMKilled=false`) và thí nghiệm `127.0.0.1` (`ss -ltnp`: healthcheck nội bộ vẫn `200`, nhưng `nginx` bị `Connection refused` trên `172.18.0.4:8000`).

### Pha 3 — Triển khai Cloud Render, Tuần 3 & Hoàn thiện nộp bài
- [ ] Triển khai Backend (Render Web Service Docker) và Frontend (Render Static Site) từ nhánh `main`.
- [ ] Kiểm chứng ảnh & video ngắn công khai trên HTTPS, thu thập `dig`, `curl -v`, `curl -w` (cold start vs warm), preflight CORS và lỗi vượt giới hạn.
- [ ] Bắt gói thực tế khi upload `<MSSV>_test.jpg` lên Cloud, lọc thành `network/week3.pcapng` và hoàn thiện `NETWORK.md` Phần Tuần 3 (6 câu hỏi mạng).
- [ ] Hoàn thiện `README.md` (sơ đồ kiến trúc đủ giao thức/cổng, rollback, giới hạn, AI disclosure, ảnh chụp), `docs/demo-guide.md` và `docs/self-evaluation.md`.
