# Ứng dụng Web Phát hiện Đối tượng YOLO — Từ Code đến Cloud

Mini project học phần **Mạng máy tính** (Giảng viên: **TS. Phùng Kiều Hà**): xây dựng ứng dụng web phát hiện đối tượng trong ảnh và video ngắn bằng **Ultralytics YOLO (`yolo11n.pt`)**, đóng gói bằng **Docker Compose + nginx reverse proxy**, triển khai HTTPS lên **Render**, và phân tích đầy đủ đường đi gói tin qua các tầng mạng (DNS, TCP, TLS 1.3, HTTP, CORS, NAT/PAT).

## Thông tin sinh viên

- **Họ và tên:** Trần Văn Vượng
- **Mã số sinh viên (MSSV):** `20233723`
- **Repository GitHub:** `https://github.com/VuongTrann101/Project-MMT` (nhánh chính: `main`)

## Liên kết triển khai Cloud (Render)

- **Frontend (Static Site):** https://yolo-mmt-frontend-20233723.onrender.com
- **Backend Health Check:** https://yolo-mmt-backend-20233723.onrender.com/health
- **Backend OpenAPI Docs:** https://yolo-mmt-backend-20233723.onrender.com/docs

---

## Kiến trúc hệ thống (Giao thức và Cổng)

```mermaid
flowchart LR
    Browser["Trình duyệt người dùng<br/>(React SPA chạy tại client)"]

    subgraph LocalDev["Chế độ Cục bộ (Tuần 1 — 2 Origins)"]
        Vite["Vite Dev Server<br/>HTTP :5173"]
        FastLocal["FastAPI + YOLO11n<br/>HTTP :8000 (127.0.0.1)"]
    end

    subgraph DockerMode["Chế độ Docker Compose (Tuần 2 — Same-Origin)"]
        Nginx["Container frontend (nginx)<br/>Host :8080 --DNAT--> Container :80"]
        FastDocker["Container backend (FastAPI + YOLO11n)<br/>Bridge DNS: backend:8000<br/>(Không mở cổng ra host)"]
    end

    subgraph CloudMode["Chế độ Cloud Render (Tuần 3 — HTTPS 2 Origins)"]
        GitHub["GitHub Repository<br/>(branch: main)"]
        RenderStatic["Render Static Site<br/>HTTPS :443 (Edge Proxy)"]
        RenderBackend["Render Web Service (Docker)<br/>HTTPS :443 --> Container :$PORT<br/>Health Check: GET /health"]
        YOLO["Ultralytics YOLO<br/>(yolo11n.pt CPU)"]
    end

    Browser -- "HTTP/1.1 :5173" --> Vite
    Browser -- "HTTP/1.1 :8000 (CORS)" --> FastLocal

    Browser -- "HTTP/1.1 :8080" --> Nginx
    Nginx -- "HTTP/1.1 :8000 (/api/, /health)" --> FastDocker

    GitHub -- "HTTPS Webhook (Auto-deploy)" --> RenderStatic
    GitHub -- "HTTPS Webhook (Auto-deploy)" --> RenderBackend
    Browser -- "HTTPS/TLS 1.3 :443" --> RenderStatic
    Browser -- "HTTPS/TLS 1.3 :443 (CORS + Preflight)" --> RenderBackend
    RenderBackend -- "In-process Python call" --> YOLO
```

---

## Tính năng chính & API Backend

Backend `FastAPI` nạp mô hình `yolo11n.pt` **đúng 1 lần duy nhất** khi khởi động (`lifespan`), chạy trên CPU (`torch.set_num_threads(1)`), kiểm tra chặt phần mở rộng + **magic bytes** + dung lượng theo từng chunk (`64 KiB`), và chỉ bật CORS cho đúng origin được cấu hình trong `ALLOWED_ORIGINS` (tuyệt đối không dùng `*`).

| Phương thức | Endpoint | Mô tả | Mã trạng thái |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Kiểm tra trạng thái dịch vụ, mô hình đã nạp, thời gian chạy và giới hạn hiện tại. | `200` |
| `POST` | `/api/detect/image` | Nhận ảnh `JPG`, `JPEG`, `PNG` qua `multipart/form-data` (`file`) + tùy chọn `confidence` (`0.05`–`0.95`). Trả danh sách đối tượng, độ tin cậy, tọa độ `[x1, y1, x2, y2]`, bảng đếm, `processing_time_ms` và ảnh đã vẽ khung (base64 JPEG). | `200`, `400`, `413`, `415` |
| `POST` | `/api/detect/video` | Nhận video ngắn `MP4` qua `multipart/form-data` (`file`) + tùy chọn `confidence`. Xử lý khung hình (resize ≤ `640px`, tối đa `15 fps`), xuất H.264 (`libx264`/`yuv420p`) và bảng đếm tổng hợp. | `200`, `400`, `413`, `415` |
| `GET` | `/api/results/{result_id}` | Phát trực tiếp hoặc tải xuống (`?download=1`) video kết quả tạm (tự động xóa sau TTL `300s`). | `200`, `404` |
| `GET` | `/docs` | Trang tài liệu tương tác OpenAPI (Swagger UI) của FastAPI. | `200` |

### Định dạng hỗ trợ và Giới hạn tài nguyên

| Hạng mục | Giới hạn mặc định | Ghi chú |
| :--- | :--- | :--- |
| Ảnh đầu vào | `JPG`, `JPEG`, `PNG` — tối đa **5 MB** | Kiểm tra magic bytes (`FF D8 FF` / `89 50 4E 47`) và giải mã Pillow. |
| Video đầu vào | `MP4` (`ftyp`) — tối đa **20 MB**, **≤ 20 giây** | Tự resize cạnh lớn nhất `≤ 640px`, giới hạn `≤ 15 fps` để tránh timeout trên CPU. |
| Mô hình | `yolo11n.pt` (COCO 80 lớp, CPU-only) | Kết quả mang tính xác suất, có thể bỏ sót vật thể nhỏ/mờ hoặc nhận diện nhầm; luôn tham khảo độ tin cậy đi kèm. |
| Cloud Free (Render) | `512 MB RAM`, `0.1 vCPU`, ổ đĩa tạm, có **cold start** | Đã tối ưu bằng multi-stage Docker export `yolo11n.pt` → `yolo11n.onnx` chạy `onnxruntime` (1 luồng) kết hợp `ffmpeg -threads 1`, giúp đỉnh RAM chỉ ~261 MB (vừa vặn `512 MB` không OOM). Dịch vụ ngủ sau 15 phút không hoạt động; request đầu tiên mất ~30–60 giây để khởi động lại container. |

---

## Hướng dẫn chạy cục bộ (Tuần 1)

### Yêu cầu môi trường
- Python `3.11` (khuyến nghị dùng `uv` trên Ubuntu 26.04 do Python hệ thống là 3.14)
- Node.js `22 LTS` & `npm`
- `ffmpeg` (để chuyển mã video kết quả sang H.264 phát được trên trình duyệt)

### 1. Chạy Backend (cổng `8000`)
```bash
cd backend
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements-dev.txt
ALLOWED_ORIGINS=http://localhost:5173 .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Chạy bộ test tự động (`8 test cases`):
```bash
cd backend
.venv/bin/pytest -v
```

### 2. Chạy Frontend (cổng `5173`)
```bash
cd frontend
npm install
VITE_API_BASE_URL=http://localhost:8000 npm run dev
```
Mở trình duyệt tại `http://localhost:5173` (và tài liệu API tại `http://localhost:8000/docs`).

---

## Hướng dẫn chạy bằng Docker Compose (Tuần 2)

Một người mới chỉ cần cài Docker + Docker Compose và chạy **đúng 1 lệnh** tại thư mục gốc repo (không cần cài Python hay Node.js trên máy):

```bash
cp .env.example .env   # (tùy chọn chỉnh giới hạn trong .env; không commit .env)
docker compose up --build
```

Sau khi container `yolo-backend` báo trạng thái `healthy`, truy cập ứng dụng tại **`http://localhost:8080`**.

### Các lệnh vận hành Docker thường dùng
```bash
# Build lại image và chạy nền (detached)
docker compose up --build -d

# Kiểm tra trạng thái container và health check
docker compose ps

# Xem log realtime của backend / frontend
docker compose logs -f backend
docker compose logs -f frontend

# Dừng và gỡ container + mạng ảo
docker compose down

# Dọn dẹp triệt để image cục bộ và bộ nhớ đệm build
docker compose down --rmi local --volumes
```

---

## Hướng dẫn triển khai Cloud trên Render (Tuần 3)

### 1. Triển khai Backend (Render Web Service — Docker)
1. Trên Render Dashboard chọn **New + → Web Service** → kết nối repo `VuongTrann101/Project-MMT`.
2. Cấu hình:
   - **Branch:** `main` (Auto-Deploy: **On Commit**, không cần CI/CD).
   - **Root Directory:** `backend`
   - **Runtime:** `Docker` (sử dụng `backend/Dockerfile`, lắng nghe `0.0.0.0:$PORT`).
   - **Health Check Path:** `/health`
3. Thêm biến môi trường (**Environment Variables**, tuyệt đối không lưu trong mã nguồn):
   - `MODEL_NAME=yolo11n.pt`
   - `DEFAULT_CONFIDENCE=0.25`
   - `MAX_IMAGE_SIZE_MB=5`
   - `MAX_VIDEO_SIZE_MB=20`
   - `MAX_VIDEO_DURATION_SEC=20`
   - `MAX_VIDEO_DIM=640`
   - `MAX_VIDEO_FPS=15`
   - `ALLOWED_ORIGINS=https://<ten-frontend>.onrender.com`

### 2. Triển khai Frontend (Render Static Site)
1. Chọn **New + → Static Site** → kết nối cùng repo `VuongTrann101/Project-MMT`.
2. Cấu hình:
   - **Branch:** `main`
   - **Root Directory:** `frontend`
   - **Build Command:** `npm ci && npm run build`
   - **Publish Directory:** `dist`
3. Thêm biến môi trường:
   - `VITE_API_BASE_URL=https://<ten-backend>.onrender.com`
4. Quay lại Backend Web Service cập nhật chính xác `ALLOWED_ORIGINS` khớp tên miền HTTPS của Frontend.

### 3. Quy trình Rollback (triển khai lại phiên bản cũ khi bản mới bị lỗi)
- **Cách 1 — Rollback tức thì trên Render Dashboard (nhanh nhất, không sửa lịch sử Git):**
  1. Mở dịch vụ bị lỗi trên Render Dashboard → chọn tab **Events / Deploys**.
  2. Tìm bản triển khai gần nhất có trạng thái **Live / Succeeded**.
  3. Bấm **Rollback to this deploy** — Render dựng lại ngay từ commit/image ổn định trước đó và kiểm tra `/health` trước khi chuyển lưu lượng.
- **Cách 2 — Hoàn tác bằng Git trên nhánh `main` (đồng bộ mã nguồn):**
  ```bash
  git log --oneline -n 5
  git revert <commit-bi-loi>
  git push origin main
  ```
  Render tự động phát hiện commit revert mới trên nhánh `main` và triển khai lại bản ổn định.

---

## Ảnh chụp màn hình ứng dụng

### Nhận diện ảnh (`20233723_test.jpg` — 5 đối tượng, `66.25 ms`)
![Kết quả nhận diện ảnh](network/screenshots/ui_image_result.png)

### Nhận diện video ngắn (`20233723_short.mp4` — 3s, 45 khung hình, `2.26s`)
![Kết quả nhận diện video](network/screenshots/ui_video_result.png)

### Ứng dụng chạy công khai HTTPS trên Render Cloud (`20233723_test.jpg` — `797.76 ms`)
![Kết quả nhận diện trực tiếp trên Render Cloud](network/screenshots/cloud_ui_image.png)

### Tài liệu OpenAPI (`/docs`)
![Trang tài liệu FastAPI OpenAPI](network/screenshots/openapi_docs.png)

---

## Hướng cải tiến trong tương lai

1. **Xuất mô hình sang ONNX Runtime (`yolo11n.onnx`) hoặc lượng tử hóa INT8:** Giảm mức tiêu thụ RAM và tăng tốc độ suy luận trên môi trường chỉ có CPU.
2. **Xử lý video bất đồng bộ (WebSocket / Job Status):** Tránh giữ kết nối HTTP POST dài dễ chạm ngưỡng timeout của reverse proxy khi xử lý video độ phân giải cao.
3. **Cache tĩnh kết hợp CDN & nén ảnh đầu vào ở trình duyệt:** Giảm kích thước upload (giảm đáng kể thời gian truyền trên đường lên băng thông thấp `10 Mb/s`).

---

## Tài liệu báo cáo, kết quả nhận diện & phân tích mạng

- **Báo cáo kỹ thuật Word (34 trang A4):** [docs/YOLO_Object_Detection_20233723.docx](docs/YOLO_Object_Detection_20233723.docx)
- **Tổng hợp hình ảnh & video kết quả phát hiện:** [docs/detection-results.md](docs/detection-results.md) (chứa ảnh kết quả và video H.264 [docs/results/video_yolo_detected.mp4](docs/results/video_yolo_detected.mp4))
- **15 câu hỏi mạng kèm output thực nghiệm:** [NETWORK.md](NETWORK.md)
- **File bắt gói đã lọc:** `network/week2.pcapng` và `network/week3.pcapng` (ảnh upload mang MSSV `20233723_test.jpg`)
- **Phần tự đánh giá cá nhân:** [docs/self-evaluation.md](docs/self-evaluation.md)
- **Kịch bản demo 10 phút:** [docs/demo-guide.md](docs/demo-guide.md)

---

## Tuyên bố sử dụng công cụ AI (AI Usage Disclosure)

Trong quá trình thực hiện mini project, sinh viên có sử dụng công cụ AI hỗ trợ lập trình (**Google Antigravity / Gemini**) cho các công việc:
- Thiết kế cấu trúc mã nguồn `FastAPI`, `React + Vite`, `Dockerfile`, `nginx.conf`, `compose.yaml` và bộ test `pytest`.
- Gợi ý các lệnh kiểm chứng mạng (`curl`, `ss`, `dig`, `iptables`, `tcpdump`, `tshark`) và rà soát trình bày tài liệu (`README.md`, `NETWORK.md`).

Toàn bộ mã nguồn đã được sinh viên kiểm thử trực tiếp trên máy thật, tự thu thập dữ liệu đo đạc/bắt gói mạng mang MSSV `20233723`, kiểm tra từng hành vi HTTP/CORS/Docker/Cloud và nắm vững cơ chế để trực tiếp giải thích trong buổi demo 10 phút.
