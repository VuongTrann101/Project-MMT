# Tiến trình toàn bộ dự án (PROCESS.md)

> File này lưu trữ <span style="color:#3b82f6">tiến trình tổng thể của mini project Mạng máy tính</span> từ đầu đến hiện tại. Đầu mỗi phiên đọc file này để nắm trạng thái mới nhất; cuối mỗi phiên cập nhật ngắn gọn, đầy đủ bằng tiếng Việt.

---

## 1. Trạng thái hiện tại

- <span style="color:#3b82f6">Trạng thái tổng thể:</span> <span style="color:#3b82f6">HOÀN TẤT 100% CẢ 4 PHA (Pha 0 → Pha 1 → Pha 2 → Pha 3)</span> — toàn bộ mã nguồn, bộ test `8/8 pytest`, Docker Compose, ứng dụng Cloud HTTPS trên Render (`engine: onnxruntime`), `15/15` câu hỏi mạng trong `NETWORK.md`, 2 file bắt gói sạch `network/week2.pcapng` & `network/week3.pcapng`, `README.md`, `docs/self-evaluation.md` và `docs/demo-guide.md` đã được kiểm chứng thực tế và đẩy lên `origin/main`.
- <span style="color:#3b82f6">URL Cloud đang hoạt động:</span> Frontend `https://yolo-mmt-frontend-20233723.onrender.com` · Backend Health `https://yolo-mmt-backend-20233723.onrender.com/health` (`HTTP/2 200`).
- <span style="color:#3b82f6">Sinh viên thực hiện:</span> Trần Văn Vượng (`MSSV: 20233723`, file ảnh bắt gói chuẩn `20233723_test.jpg`).
- <span style="color:#3b82f6">Kho lưu trữ GitHub:</span> `git@github.com:VuongTrann101/Project-MMT.git` (nhánh `main`).
- <span style="color:#3b82f6">Quyết định kỹ thuật cuối cùng:</span> `yolo11n.pt` (export multi-stage sang `yolo11n.onnx` chạy `onnxruntime` 1 luồng + `ffmpeg -threads 1`, đỉnh RAM ~261 MB vừa vặn Render Free 512 MB), ảnh ≤ `5 MB` trả base64, video MP4 ≤ `20 MB` / ≤ `20s` xuất H.264 qua URL tạm tự dọn theo TTL; Frontend React + Vite CSS thuần tối giản.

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
- [x] Triển khai Backend (`https://yolo-mmt-backend-20233723.onrender.com`, multi-stage Docker `onnxruntime`, Health Check `/health`) và Frontend (`https://yolo-mmt-frontend-20233723.onrender.com`, Static Site) từ nhánh `main` (auto-deploy).
- [x] Kiểm chứng thành công cả ảnh (`20233723_test.jpg`, `797.76 ms`, 5 đối tượng) lẫn video ngắn (`20233723_short.mp4`, `3s`, 15 khung H.264, `14.90s`, không OOM) trực tiếp trên Cloud HTTPS.
- [x] Thu thập đủ bằng chứng `dig`, `curl -v` (TLS 1.3, `Google Trust Services`, ALPN `h2`), `OPTIONS` preflight CORS, `curl -w` (cold/warm), lỗi `400`/`415` (`x-render-origin-server: uvicorn`) so với `502` (`Render`).
- [x] Bắt và lọc sạch `network/week3.pcapng` (`588 KB`, 316 gói gồm DNS, TCP handshake, TLS `ClientHello` SNI, `ServerHello` và `0` chuỗi plaintext `20233723_test`); hoàn thiện đủ <span style="color:#3b82f6">15/15 câu hỏi mạng</span> trong `NETWORK.md`.
- [x] Hoàn thiện `README.md`, `docs/demo-guide.md`, `docs/self-evaluation.md` và kiểm toán sạch repo (0 secret, 0 `.env`/`.venv`/`node_modules`).
- [x] Biên soạn lại hoàn toàn báo cáo Word phiên bản cuối `docs/YOLO_Object_Detection_20233723.docx` (34 trang A4, `7.2 MB`, thay thế bản cũ `docs/Bao_cao_Project_MMT.docx` đã xóa) theo quy trình duyệt từng chương từ Chương 1 đến Chương 5 + Tài liệu tham khảo trên mẫu bìa chuẩn `Bao_cao_Project_MMT_Template.docx`: áp dụng lùi đầu dòng `1.0 cm`, dấu gạch dài `–`, dùng trực tiếp thuật ngữ tiếng Anh chuyên ngành, văn phong kỹ thuật khách quan, mục lục tự động `<w:sdt>` đồng bộ 25 đầu mục theo số trang thật (1 trang), 19 hình ảnh không lặp lại (gồm sơ đồ tinh giản, giao diện Web thật nhận diện video `video_yolo_input.mp4`, giao diện Cloud HTTPS nhận diện `vietnam_street.jpg`, đối chiếu song song lỗi CORS, trạng thái hai URL Render và khung kết quả lệnh/`tshark`/`pytest`), 9 bảng native và 1 khối output.
- [x] Kiểm tra toàn diện 7/7 hạng mục (`8/8 pytest`, `vite build`, Docker `healthy`, Cloud HTTPS `HTTP/2 200`, `week2.pcapng` & `week3.pcapng`, kiểm toán secret và báo cáo Word), tạo mục tổng hợp ảnh và video kết quả phát hiện riêng tại `docs/detection-results.md` cùng `docs/results/` (`20233723_test_detected.jpg`, `vietnam_street_detected.jpg`, `video_yolo_detected.mp4`), cập nhật `README.md` và đẩy đầy đủ lên GitHub `origin/main`.
