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

### Câu 1. `docker network inspect` — Subnet, Gateway, IP Private

#### Bằng chứng thực nghiệm (`docker network inspect projectmmt_yolo-net`)
```json
{
  "Name": "projectmmt_yolo-net",
  "Id": "7ac1becc0e8c75fe2ee990eef1d62fac9adaca4820462b6c4ca67b503b626cd4",
  "Driver": "bridge",
  "IPAM": {
    "Config": [
      {
        "Subnet": "172.18.0.0/16",
        "Gateway": "172.18.0.1"
      }
    ]
  },
  "Containers": {
    "yolo-backend": { "IPv4Address": "172.18.0.2/16", "MacAddress": "b6:bf:3c:13:01:e6" },
    "yolo-frontend": { "IPv4Address": "172.18.0.3/16", "MacAddress": "a2:6b:f1:55:78:f0" }
  }
}
```

#### Phân tích chi tiết
- **Bridge interface trên host:** `br-7ac1becc0e8c` (12 ký tự đầu của Network ID).
- **Subnet:** `172.18.0.0/16` · **Gateway:** `172.18.0.1`.
- **Địa chỉ IP từng container:** `yolo-backend` = `172.18.0.2/16`, `yolo-frontend` = `172.18.0.3/16`.
- **Dải địa chỉ private:** Subnet `172.18.0.0/16` thuộc khối địa chỉ private lớp B theo **RFC 1918 (`172.16.0.0/12`, từ `172.16.0.0` đến `172.31.255.255`)**.
- **Vì sao hai máy tính khác nhau có thể dùng trùng dải `172.18.0.2` mà không xung đột?**
  Địa chỉ private RFC 1918 chỉ có phạm vi cục bộ bên trong mạng bridge riêng của từng máy host và **không được định tuyến trực tiếp trên Internet công cộng**. Khi container đi ra ngoài, Docker dùng luật **MASQUERADE (SNAT)** đổi địa chỉ nguồn sang IP của máy host; khi bên ngoài gọi vào, chỉ đi qua cổng đã publish trên host (`8080`) rồi mới được **DNAT** vào container. Do đó hai máy host khác nhau hoàn toàn tách biệt về miền định tuyến L2/L3.

---

### Câu 2. Phân giải DNS nội bộ Docker (`getent hosts backend`, `/etc/resolv.conf`) và lỗi `localhost:8000`

#### Bằng chứng thực nghiệm bên trong container `yolo-frontend`
```text
$ docker exec yolo-frontend cat /etc/resolv.conf
nameserver 127.0.0.11
search .
options edns0 trust-ad ndots:0

$ docker exec yolo-frontend getent hosts backend
172.18.0.2        backend  backend

$ docker exec yolo-frontend wget -qO- -T 3 http://localhost:8000/health
wget: can't connect to remote host: Connection refused
```

#### Phân tích chi tiết
- **Kết quả phân giải:** Tên service `backend` được phân giải thành IP **`172.18.0.2`** bởi **Docker Embedded DNS Server lắng nghe tại `127.0.0.11`** (ghi trong `/etc/resolv.conf`). Docker tự động đăng ký tên service định nghĩa trong `compose.yaml` (`backend`, `frontend`) vào DNS nội bộ này trên mạng bridge do người dùng tạo (`projectmmt_yolo-net`).
- **Vì sao gọi `http://localhost:8000` từ bên trong container `yolo-frontend` lại thất bại?**
  Mỗi container chạy trong một **Linux Network Namespace riêng biệt** có giao diện loopback `lo` (`127.0.0.1`) độc lập. Trong container `yolo-frontend`, `localhost` trỏ về **chính container `yolo-frontend`**, nơi chỉ có `nginx` đang lắng nghe cổng `80` (không có tiến trình nào lắng nghe cổng `8000`), nên nhân Linux trả ngay `TCP RST` (`Connection refused`). Muốn gọi backend phải dùng tên service `http://backend:8000`.

---

### Câu 3. Vị trí thực thi React JS và vai trò reverse proxy `nginx` làm mất lỗi CORS

- **Code React chạy ở đâu?**
  Code React (HTML/CSS/JS sau khi build bằng Vite) chỉ được lưu tĩnh trong `/usr/share/nginx/html` của container `yolo-frontend` để gửi xuống mạng, còn **nơi thực thi mã JavaScript (`fetch()`) là trình duyệt web trên máy người dùng**, không phải bên trong container `yolo-frontend`.
- **Vì sao cần `nginx` chuyển tiếp `/api/` tới `http://backend:8000`?**
  1. Container `yolo-backend` không mở cổng `8000` ra máy host và tên DNS `backend` chỉ phân giải được *bên trong* mạng ảo Docker — trình duyệt trên máy người dùng không thể truy cập trực tiếp `http://backend:8000`.
  2. Do đó, trình duyệt gửi mọi yêu cầu (`/`, `/api/detect/image`, `/api/detect/video`, `/health`) tới cùng địa chỉ **`http://localhost:8080`** (container `nginx`). Sau đó `nginx` (nằm trong cùng mạng `projectmmt_yolo-net`) đóng vai trò **reverse proxy**, tự chuyển tiếp các request `/api/` tới `http://backend:8000`.
- **Vì sao cách này làm mất lỗi CORS khi chạy cục bộ?**
  Trình duyệt tải trang web từ origin `http://localhost:8080` và gửi `fetch("/api/detect/image")` cũng tới đúng origin **`http://localhost:8080`** (cùng `scheme=http`, `host=localhost`, `port=8080` → **Same-Origin**). Vì không còn là yêu cầu cross-origin, trình duyệt không kích hoạt kiểm tra CORS và không cần gửi preflight `OPTIONS`.
- **Bằng chứng kiểm chứng thực tế trên trình duyệt tại `http://localhost:8080`:**
  - Request gửi đi: `POST http://localhost:8080/api/detect/image?confidence=0.25` với header `sec-fetch-site: same-origin`.
  - Phản hồi nhận về: `HTTP/1.1 200 OK`, header `server: nginx/1.27.5`, `content-type: application/json` (5 đối tượng trong `117.45 ms`).
  - **0 request `OPTIONS` preflight** và **0 lỗi CORS** trong DevTools Console.

---

### Câu 4. `docker compose ps`, luật DNAT trong `iptables -t nat -L -n` và thí nghiệm `127.0.0.1`

#### Bằng chứng thực nghiệm (`docker compose ps`, `ss -ltnp` trên host và `iptables -t nat -L -n`)
```text
$ docker compose ps
NAME            IMAGE                 SERVICE    STATUS                   PORTS
yolo-backend    projectmmt-backend    backend    Up 5 seconds (healthy)   8000/tcp
yolo-frontend   projectmmt-frontend   frontend   Up Less than a second    0.0.0.0:8080->80/tcp, [::]:8080->80/tcp

$ ss -ltnp | grep -E "State|:8080|:8000"
State  Recv-Q Send-Q Local Address:Port  Peer Address:Port  Process
LISTEN 0      4096         0.0.0.0:8080       0.0.0.0:*     users:(("docker-proxy",pid=95819,fd=7))
LISTEN 0      4096            [::]:8080          [::]:*     users:(("docker-proxy",pid=95826,fd=7))
```
*(Chỉ duy nhất cổng `8080` được mở ra máy host; cổng `8000` của `yolo-backend` chỉ tồn tại nội bộ.)*

**Luật NAT trong `sudo iptables -t nat -L -n`:**
```text
Chain POSTROUTING (policy ACCEPT)
target      prot opt source          destination
MASQUERADE  all  --  172.18.0.0/16   0.0.0.0/0

Chain DOCKER (2 references)
target      prot opt source          destination
DNAT        tcp  --  0.0.0.0/0       0.0.0.0/0    tcp dpt:8080 to:172.18.0.3:80
```

#### So sánh luật DNAT với bảng NAT/PAT trong bài giảng
- Luật `DNAT tcp dpt:8080 to:172.18.0.3:80` tương đương một **mục ánh xạ tĩnh Port Forwarding (Static PAT/DNAT)** trong bảng NAT ở bài giảng: mọi gói TCP đi tới `<Host IP>:8080` sẽ được viết lại (rewrite) trường **Destination IP → `172.18.0.3`** và **Destination Port → `80`**, đồng thời hệ thống theo dõi kết nối (`conntrack`) tự đảo ngược địa chỉ nguồn trên chiều gói phản hồi về client.
- Chiều ngược lại (container đi ra Internet), luật `MASQUERADE` cho `172.18.0.0/16` tương ứng với **Dynamic PAT (NAPT/SNAT)** trong bài giảng: nhiều container dùng chung IP của máy host bằng cách phân biệt qua số hiệu cổng nguồn tạm.

#### Thí nghiệm tạm đổi backend sang lắng nghe `127.0.0.1`
```text
# 1. Socket lắng nghe bên trong container backend chạy --host 127.0.0.1:
$ docker exec yolo-loopback-test ss -ltnp
State  Recv-Q Send-Q Local Address:Port  Peer Address:Port  Process
LISTEN 0      2048       127.0.0.1:8000       0.0.0.0:*     users:(("uvicorn",pid=7,fd=11))
LISTEN 0      4096      127.0.0.11:33651      0.0.0.0:*

# 2. Health check chạy TỪ BÊN TRONG chính container backend:
$ docker exec yolo-loopback-test python -c "import urllib.request; print('INTERNAL_HEALTH_HTTP=', urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).status)"
INTERNAL_HEALTH_HTTP= 200

# 3. Kết nối từ container yolo-frontend (nginx) qua IP bridge của container backend (172.18.0.4:8000):
$ docker exec yolo-frontend wget -qO- -T 3 http://yolo-loopback-test:8000/health
wget: can't connect to remote host (172.18.0.4): Connection refused
```

- **Health check có còn qua không? Giải thích bằng `ss -ltnp`:**
  - **Health check của Docker (`http://127.0.0.1:8000/health`) VẪN QUA (`HTTP 200`, container vẫn báo `healthy`)** vì lệnh health check chạy *bên trong cùng network namespace* của container backend nên truy cập được socket `127.0.0.1:8000` (giao diện loopback `lo`).
  - **Tuy nhiên lưu lượng thực từ `nginx` (`yolo-frontend`) tới `backend:8000` (`172.18.0.4:8000`) bị từ chối ngay (`Connection refused` / `502 Bad Gateway`)**, vì `ss -ltnp` chứng minh `uvicorn` chỉ mở socket trên `127.0.0.1:8000` chứ không mở trên giao diện mạng `eth0` (`172.18.0.4`). Do đó trong Docker/Cloud, backend **bắt buộc lắng nghe `0.0.0.0`** (mọi interface).
- *(Kiểm chứng bổ sung giới hạn RAM Render Free: chạy container với `--memory=512m --memory-swap=512m` và xử lý lần lượt cả ảnh `20233723_test.jpg` lẫn video `20233723_short.mp4` chỉ tiêu thụ **`335.4 MiB / 512 MiB` (`65.52%`)**, `OOMKilled=false`.)*

---

### Câu 5. Phân tích file bắt gói `network/week2.pcapng` trên bridge `br-7ac1becc0e8c`

File đã lọc sạch: **[network/week2.pcapng](network/week2.pcapng)** (`503 KB`, gồm đúng các gói TCP/HTTP giữa `yolo-frontend` `172.18.0.3` và `yolo-backend` `172.18.0.2` khi upload ảnh **`20233723_test.jpg`** qua `http://localhost:8080/api/detect/image`).

#### Bằng chứng phân tích gói tin (`tshark -r network/week2.pcapng`)
```text
Frame  Time(s)   Source -> Destination       Proto  Info
  1    0.000000  172.18.0.3 -> 172.18.0.2    TCP    52924 -> 8000 [SYN] Seq=0 MSS=1460
  2    0.000023  172.18.0.2 -> 172.18.0.3    TCP    8000 -> 52924 [SYN, ACK] Seq=0 Ack=1
  3    0.000038  172.18.0.3 -> 172.18.0.2    TCP    52924 -> 8000 [ACK] Seq=1 Ack=1
  4    0.000094  172.18.0.3 -> 172.18.0.2    TCP    POST /api/detect/image HTTP/1.1 (headers)
 ...
 18    0.000470  172.18.0.3 -> 172.18.0.2    HTTP   POST /api/detect/image HTTP/1.1 (JPEG JFIF image)
 20    1.863152  172.18.0.2 -> 172.18.0.3    TCP    HTTP/1.1 200 OK (headers)
 ...
 42    1.863743  172.18.0.2 -> 172.18.0.3    HTTP   HTTP/1.1 200 OK, JSON (application/json)
 44    1.864193  172.18.0.3 -> 172.18.0.2    TCP    52924 -> 8000 [FIN, ACK]
 45    1.864216  172.18.0.2 -> 172.18.0.3    TCP    8000 -> 52924 [ACK]
```

**Trích xuất tầng HTTP rõ (plaintext) trong `network/week2.pcapng`:**
```text
Frame 18 (Request):
  POST /api/detect/image HTTP/1.1
  Host: localhost
  Content-Length: 137626
  Content-Type: multipart/form-data; boundary=------------------------fA4qF5xvv0VTicZCX2lH94
  Content-Disposition: form-data; name="file"; filename="20233723_test.jpg"
  Content-Type: image/jpeg

Frame 42 (Response):
  HTTP/1.1 200 OK
  content-length: 371609
  content-type: application/json
  JSON body: {"filename":"20233723_test.jpg","size_bytes":137419,"model":"yolo11n.pt",
              "processing_time_ms":1830.07,"total_objects":5,"counts_by_class":{"person":4,"bus":1},...}
```

#### Giải thích từng thành phần trong `week2.pcapng`
1. **Truy vấn DNS cho tên `backend` (nếu có):** Không xuất hiện trên interface `br-7ac1becc0e8c` vì DNS nội bộ Docker nằm trên địa chỉ loopback `127.0.0.11` bên trong network namespace của container `yolo-frontend` (và `nginx` đã phân giải tên `backend` → `172.18.0.2` từ lúc khởi động).
2. **Bắt tay TCP 3 bước giữa `nginx` và `backend`:** Thể hiện rõ ở **Frame 1 (`SYN`) → Frame 2 (`SYN, ACK`) → Frame 3 (`ACK`)** giữa `172.18.0.3:52924` và `172.18.0.2:8000`, tổng RTT nội bộ chỉ **`0.023 ms`**.
3. **HTTP POST chứa ảnh:** Từ **Frame 4 đến Frame 18**, toàn bộ header, tên file mang MSSV **`20233723_test.jpg`** và dữ liệu nhị phân ảnh JPEG (`137,626 bytes`) đều truyền ở dạng **plaintext không mã hóa** trên mạng nội bộ Docker.
4. **Response JSON:** Sau **`~1.86 giây`** suy luận YOLO (`processing_time_ms: 1830.07`), `backend` trả về **Frame 20–42** (`HTTP/1.1 200 OK`, `application/json`, `371,609 bytes`) ở dạng đọc rõ hoàn toàn, rồi đóng kết nối TCP gọn ở **Frame 44–45**.

---

## Phần Tuần 3 — Cloud Render, DNS công khai, TLS 1.3, CORS, Cold Start & `week3.pcapng`

> *(Đang chờ triển khai Backend Docker Web Service + Frontend Static Site lên Render và chạy kịch bản thu thập `tmp/run_phase3_evidence.sh`.)*

### Câu 1. Phân giải DNS công khai (`dig` cho frontend và backend)
### Câu 2. Phân tích bắt tay TLS 1.3, chứng chỉ và ALPN (`curl -v https://<backend>/health`)
### Câu 3. Vì sao trên Cloud cần cấu hình lại CORS & bằng chứng preflight `OPTIONS`
### Câu 4. Đo thời gian `curl -w` (Cold Start vs Warm) và tách từng giai đoạn mạng
### Câu 5. Upload vượt giới hạn & video quá dài trên Cloud — Phân biệt lỗi do FastAPI hay Proxy
### Câu 6. Phân tích `network/week3.pcapng` và so sánh với `network/week2.pcapng`
