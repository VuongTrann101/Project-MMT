# Phân tích Mạng máy tính (`NETWORK.md`)

- **Học phần:** Mạng máy tính — GV: TS. Phùng Kiều Hà
- **Sinh viên thực hiện:** Trần Văn Vượng — **MSSV:** `20233723`
- **File ảnh thử nghiệm chuẩn:** `20233723_test.jpg` (`137,419 bytes`, `810×1080`)

---

## Phần Tuần 1 — Mô hình Client–Server, Socket, HTTP, CORS và Hiệu năng

### Câu 1. Phân tích HTTP request/response với `curl -v` và socket lắng nghe với `ss -ltnp`

#### Bằng chứng thực nghiệm

**Lệnh kiểm tra socket backend (`ss -ltnp`):**
```text
State  Recv-Q Send-Q Local Address:Port  Peer Address:Port  Process
LISTEN 0      2048       127.0.0.1:8000       0.0.0.0:*     users:(("python",pid=83970,fd=26))
```

**Lệnh gửi ảnh (`curl -v -F "file=@tmp/20233723_test.jpg" http://localhost:8000/api/detect/image`):**
```text
* Host localhost:8000 was resolved.
* IPv6: ::1
* IPv4: 127.0.0.1
*   Trying [::1]:8000...
* connect to ::1 port 8000 from ::1 port 57760 failed: Connection refused
*   Trying 127.0.0.1:8000...
* Established connection to localhost (127.0.0.1 port 8000) from 127.0.0.1 port 46106
* using HTTP/1.x
> POST /api/detect/image HTTP/1.1
> Host: localhost:8000
> User-Agent: curl/8.18.0
> Accept: */*
> Content-Length: 137626
> Content-Type: multipart/form-data; boundary=------------------------Xi02e0vgqXlxGfCiEZLky3
>
} [65325 bytes data]
* upload completely sent off: 137626 bytes
< HTTP/1.1 200 OK
< date: Tue, 22 Dec 2026 11:10:43 GMT
< server: uvicorn
< content-length: 369868
< content-type: application/json
```

**Trích đoạn JSON phản hồi:**
```json
{
  "filename": "20233723_test.jpg",
  "size_bytes": 137419,
  "model": "yolo11n.pt",
  "width": 810,
  "height": 1080,
  "confidence_threshold": 0.25,
  "processing_time_ms": 668.23,
  "total_objects": 5,
  "counts_by_class": { "person": 4, "bus": 1 }
}
```

#### Phân tích chi tiết
- **Dòng request (Request Line):** `POST /api/detect/image HTTP/1.1` — gồm phương thức `POST`, đường dẫn tài nguyên `/api/detect/image` và phiên bản giao thức `HTTP/1.1`.
- **Header `Content-Type`:** `multipart/form-data; boundary=------------------------Xi02e0vgqXlxGfCiEZLky3`.
  - **Vì sao dùng `multipart/form-data`:** Khi tải file nhị phân (ảnh JPEG) qua HTTP, mã hóa kiểu `application/x-www-form-urlencoded` phải chuyển từng byte nhị phân sang dạng `%XX` làm phình dung lượng gấp ~3 lần. `multipart/form-data` cho phép truyền nguyên vẹn dữ liệu nhị phân của file kèm metadata (`filename`, `Content-Type: image/jpeg`) và các trường form khác trong cùng một HTTP body.
  - **Vai trò của `boundary`:** Là chuỗi phân cách duy nhất không xuất hiện trong dữ liệu, giúp server (`FastAPI` / `python-multipart`) biết chính xác điểm bắt đầu và kết thúc của từng phần (part) bên trong thân request.
- **Header `Content-Length`:**
  - Request: `137626` bytes = kích thước ảnh `20233723_test.jpg` (`137,419` bytes) + `207` bytes phần đóng khung `boundary` và header `Content-Disposition`/`Content-Type` của part.
  - Response: `369868` bytes (`application/json`, chứa metadata phát hiện và ảnh đã vẽ khung mã hóa base64).
- **Mã trạng thái:** `200 OK` — yêu cầu thành công và server trả về kết quả suy luận YOLO.
- **Địa chỉ IP và cổng backend đang lắng nghe:** Kiểm tra bằng `ss -ltnp` cho thấy tiến trình `python` (`uvicorn`, PID `83970`) lắng nghe ở socket TCP **`127.0.0.1:8000`** (chỉ giao diện loopback IPv4; vì vậy `curl` thử IPv6 `[::1]:8000` bị `Connection refused` rồi tự chuyển sang `127.0.0.1:8000` từ cổng nguồn tạm `46106`).

---

### Câu 2. Hai origin khác nhau (`:5173` vs `:8000`) và thí nghiệm tạm tắt CORS

#### Vì sao `http://localhost:5173` và `http://localhost:8000` là hai origin khác nhau?
Theo chuẩn **Same-Origin Policy (SOP)** của trình duyệt (RFC 6454), một *origin* được xác định bởi bộ ba **(scheme, host, port)**:
- Frontend: `("http", "localhost", 5173)`
- Backend: `("http", "localhost", 8000)`

Tuy cùng `scheme` (`http`) và cùng `host` (`localhost`), nhưng **khác cổng (`5173 != 8000`)**, nên trình duyệt coi đây là hai origin hoàn toàn khác nhau (*cross-origin*).

#### Bằng chứng khi tạm tắt CORS (`ALLOWED_ORIGINS=""`)

**1. Log phía Backend (`uvicorn`) xác nhận server vẫn xử lý thành công và trả về `200 OK`:**
```text
2026-12-22 18:38:13,007 [INFO] yolo-backend: CORS allowed origins: []
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     127.0.0.1:46818 - "GET /health HTTP/1.1" 200 OK
INFO:     127.0.0.1:49216 - "POST /api/detect/image?confidence=0.25 HTTP/1.1" 200 OK
```

**2. Lỗi thực tế trong Chromium Console / DevTools:**
```text
Access to fetch at 'http://localhost:8000/api/detect/image' from origin 'http://localhost:5173/'
has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present on the requested resource.
```
Trạng thái mạng trình duyệt ghi nhận: `net::ERR_FAILED (CORS: MissingAllowOriginHeader)`.

**3. Ảnh chụp giao diện khi trình duyệt chặn phản hồi CORS:**

![Lỗi CORS khi tạm tắt ALLOWED_ORIGINS](network/screenshots/week1_q2_cors_error.png)

#### Giải thích vì sao server vẫn trả `200 OK` mà trình duyệt vẫn báo lỗi
1. Request `POST /api/detect/image` với `FormData` (`Content-Type: multipart/form-data`, không có header tùy biến) thuộc nhóm **CORS simple request**, nên trình duyệt gửi thẳng HTTP POST tới `http://localhost:8000` mà không gửi preflight `OPTIONS`.
2. Backend nhận đủ ảnh, chạy YOLO bình thường và trả về `HTTP/1.1 200 OK` kèm JSON kết quả — tuy nhiên vì đã tắt CORS, phản hồi **không có header `Access-Control-Allow-Origin: http://localhost:5173`**.
3. **CORS là cơ chế bảo mật do trình duyệt thực thi (không phải tường lửa chặn gói ở phía server):** Khi nhận gói `200 OK` về, nhân trình duyệt kiểm tra thấy thiếu `Access-Control-Allow-Origin` khớp với `http://localhost:5173`, nên **chặn mã JavaScript (`fetch()`) đọc nội dung response** và ném ngoại lệ `TypeError: Failed to fetch`.

---

### Câu 3. Kiểm tra đầu vào: file văn bản đổi đuôi `.jpg` và file vượt giới hạn

#### Bằng chứng thực nghiệm

**1. Gửi file văn bản đổi đuôi thành `.jpg` (`tmp/fake.jpg`, nội dung 50 byte plain text):**
```text
$ curl -i -s -F "file=@tmp/fake.jpg" http://localhost:8000/api/detect/image
HTTP/1.1 415 Unsupported Media Type
date: Tue, 22 Dec 2026 11:10:43 GMT
server: uvicorn
content-length: 181
content-type: application/json

{"detail":"Nội dung thực tế của file không khớp định dạng ảnh JPG/PNG (kiểm tra magic bytes thất bại). Không chấp nhận file đổi đuôi giả mạo."}
```

**2. Gửi file vượt giới hạn 5 MB (`tmp/oversized.jpg`, dung lượng 6.1 MB):**
```text
$ curl -i -s -F "file=@tmp/oversized.jpg" http://localhost:8000/api/detect/image
HTTP/1.1 100 Continue

HTTP/1.1 413 Request Entity Too Large
date: Tue, 22 Dec 2026 11:10:43 GMT
server: uvicorn
content-length: 80
content-type: application/json

{"detail":"Kích thước file ảnh vượt quá giới hạn tối đa 5 MB."}
```

**3. Xác nhận server vẫn hoạt động ổn định sau khi nhận file lỗi:**
```text
$ curl -s http://localhost:8000/health
{"status":"ok","model":"yolo11n.pt","model_loaded":true,"model_load_time_ms":48.7,"uptime_sec":4.01,...}
```

#### Lý do chọn từng mã trạng thái HTTP
- **`415 Unsupported Media Type`** cho file văn bản đổi đuôi `.jpg`: Theo RFC 9110, mã `415` biểu thị server từ chối xử lý vì **định dạng/kiểu dữ liệu (media type) của payload không được hỗ trợ**. Backend không tin vào tên file `.jpg` mà kiểm tra **magic bytes** đầu file (`FF D8 FF` cho JPEG, `89 50 4E 47 0D 0A 1A 0A` cho PNG); khi không khớp, trả `415` thay vì cố giải mã gây crash. (Mã `400 Bad Request` chỉ dùng khi đúng là ảnh JPG/PNG nhưng cấu trúc bị hỏng hoặc tham số như `confidence` / thời lượng video không hợp lệ).
- **`413 Content Too Large` (Request Entity Too Large)** cho file vượt `5 MB`: Theo RFC 9110, mã `413` chỉ rõ **kích thước thân thông điệp vượt quá giới hạn máy chủ cho phép**. Backend đọc file theo từng khối `64 KiB` và dừng ngay khi vượt `5 MB`, giúp bảo vệ RAM không bị tràn.

---

### Câu 4. Ước tính thời gian upload video 20 MB và so sánh với thời gian xử lý YOLO

#### 1. Công thức và kết quả ước tính thời gian truyền (Transmission Delay, bỏ qua trễ lan truyền)
Thời gian truyền $T_{\text{tx}} = \dfrac{L}{R}$, trong đó kích thước video $L = 20\text{ MB}$:

| Quy ước dung lượng | Tổng số bit ($L$) | Đường lên $R = 10\text{ Mb/s}$ | Đường lên $R = 100\text{ Mb/s}$ |
| :--- | :--- | :--- | :--- |
| Hệ thập phân SI ($1\text{ MB} = 10^6\text{ B}$) | $20 \times 10^6 \times 8 = 160\text{ Mb}$ | **$16.00\text{ giây}$** | **$1.60\text{ giây}$** |
| Hệ nhị phân IEC ($1\text{ MiB} = 2^{20}\text{ B}$) | $20 \times 2^{20} \times 8 = 167.77\text{ Mb}$ | **$16.78\text{ giây}$** | **$1.68\text{ giây}$** |

*(Thực tế qua mạng HTTP/TCP/IP sẽ thêm khoảng 3–5% overhead cho header Ethernet/IP/TCP và `multipart/form-data`, tức khoảng `16.8–17.5s` ở `10 Mb/s` và `1.7–1.8s` ở `100 Mb/s`.)*

#### 2. So sánh với thời gian xử lý YOLO đo thực tế trên CPU
Từ output thật của `POST /api/detect/video` trên máy cục bộ với video mẫu `20233723_short.mp4` (`3.0s`, `45 khung hình` ở `15 fps`, resize `480×640`):
- Thời gian xử lý YOLO đo được: **`2,172.87 ms` (`2.17 giây`)**, tương đương **`~48.3 ms / khung hình`** (trên CPU máy tính cá nhân).
- Nếu ngoại suy cho một video dài `20s` ở `15 fps` (`300 khung hình`):
  - Trên **CPU máy cục bộ** (`~48.3 ms/khung`): thời gian xử lý YOLO ≈ **$14.5\text{ giây}$**.
  - Trên **Cloud gói miễn phí Render (`0.1 vCPU`)**: tốc độ CPU chậm hơn ~5–10 lần, thời gian suy luận có thể lên tới **$60\text{–}120+\text{ giây}$**.

#### 3. Kết luận: Phần nào chiếm nhiều thời gian hơn?
- Với **đường lên chậm (`10 Mb/s`) và máy cục bộ mạnh**: thời gian **upload (`~16–16.8s`) tương đương hoặc lớn hơn** thời gian xử lý YOLO (`~2.2s` cho video 3s, `~14.5s` cho video 20s) — cổ chai nằm ở **băng thông đường lên**.
- Với **đường lên nhanh (`100 Mb/s`)** hoặc khi chạy trên **server CPU-only tài nguyên thấp (Render Free)**: thời gian upload chỉ còn **`~1.6–1.7s`**, trong khi **xử lý YOLO + mã hóa video H.264 chiếm phần lớn tổng thời gian** (chiếm 85%–98% tổng độ trễ). Vì vậy ở Pha 2–3, hệ thống giới hạn kích thước khung `640px`, giới hạn `15 fps` và giới hạn thời lượng tối đa `20s` để tránh timeout.

---

## Phần Tuần 2 — Docker Bridge, Subnet Private, DNS nội bộ, NAT/PAT & `week2.pcapng`

> *(Đang chờ chạy kịch bản kiểm chứng Docker & bắt gói `sudo bash tmp/run_phase2_evidence.sh` để điền toàn bộ output thật và phân tích gói tin `network/week2.pcapng`.)*

### Câu 1. `docker network inspect` — Subnet, Gateway, IP Private
- *Chờ output thật từ `docker network inspect`.*

### Câu 2. Phân giải DNS nội bộ Docker (`getent hosts backend`, `/etc/resolv.conf`) và lỗi `localhost:8000`
- *Chờ output thật từ container `yolo-frontend`.*

### Câu 3. Vị trí thực thi React JS và vai trò reverse proxy `nginx` làm mất lỗi CORS
- *Chờ ghép kèm ảnh/log kiểm chứng cùng origin qua `http://localhost:8080`.*

### Câu 4. `docker compose ps`, luật DNAT trong `iptables -t nat -L -n` và thí nghiệm `127.0.0.1`
- *Chờ output thật `iptables` và `ss -ltnp` trong container.*

### Câu 5. Phân tích file bắt gói `network/week2.pcapng` trên bridge `br-<id>`
- *Chờ bắt gói với `20233723_test.jpg` và phân tích bằng `tshark`/Wireshark.*

---

## Phần Tuần 3 — Cloud Render, DNS công khai, TLS 1.3, CORS, Cold Start & `week3.pcapng`

> *(Đang chờ triển khai Backend Docker Web Service + Frontend Static Site lên Render và chạy kịch bản thu thập `tmp/run_phase3_evidence.sh`.)*

### Câu 1. Phân giải DNS công khai (`dig` cho frontend và backend)
### Câu 2. Phân tích bắt tay TLS 1.3, chứng chỉ và ALPN (`curl -v https://<backend>/health`)
### Câu 3. Vì sao trên Cloud cần cấu hình lại CORS & bằng chứng preflight `OPTIONS`
### Câu 4. Đo thời gian `curl -w` (Cold Start vs Warm) và tách từng giai đoạn mạng
### Câu 5. Upload vượt giới hạn & video quá dài trên Cloud — Phân biệt lỗi do FastAPI hay Proxy
### Câu 6. Phân tích `network/week3.pcapng` và so sánh với `network/week2.pcapng`
