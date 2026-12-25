# Kịch bản Demo 10 phút & Ghi chú Trả lời Phản biện (`docs/demo-guide.md`)

> Áp dụng kỹ năng `study-and-explain`: giải thích từ bản chất, chỉ rõ từng tầng mạng và gắn liền với số liệu thực nghiệm thật của sinh viên <span style="color:#3b82f6">Trần Văn Vượng (MSSV: 20233723)</span>.

---

## 1. Phân bổ thời gian Demo (10 phút)

1. <span style="color:#3b82f6">Phút 0–1 (Chuẩn bị trước giờ demo 3 phút):</span> Mở sẵn URL Frontend trên Render và gọi `/health` trước vài phút để đánh thức container khỏi trạng thái cold start.
2. <span style="color:#3b82f6">Phút 1–3 (Demo trực tiếp trên Cloud):</span>
   - Upload ảnh `20233723_test.jpg` → chỉ ra khung vẽ `bus` (`94.0%`), `4 person`, thời gian xử lý YOLO và độ tin cậy trên từng đối tượng.
   - Chuyển sang tab Video, upload `20233723_short.mp4` (`3s`) → phát trực tiếp video H.264 đã vẽ khung và chỉ bảng đếm tổng hợp.
   - Thử upload nhanh `fake.jpg` (file text đổi đuôi) → chỉ thông báo lỗi `HTTP 415` và hệ thống không sập.
3. <span style="color:#3b82f6">Phút 3–6 (Giải thích sơ đồ kiến trúc & đường đi 1 request qua các tầng):</span>
   - Mở sơ đồ trong `README.md`, đi lần lượt từ trình duyệt:
     1. <span style="color:#3b82f6">DNS công khai:</span> phân giải tên miền frontend/backend sang IP edge proxy của Render (không phải IP container).
     2. <span style="color:#3b82f6">TCP (Tầng Giao vận):</span> bắt tay 3 bước (`SYN`, `SYN-ACK`, `ACK`) tới cổng `443` — tốn `1 RTT`.
     3. <span style="color:#3b82f6">TLS 1.3 (Bảo mật):</span> `ClientHello` (gửi tên miền trong `SNI`, thương lượng `ALPN`) và `ServerHello` — tốn thêm `1 RTT` (tổng `2 RTT` trước khi byte HTTP đầu tiên đi ra).
     4. <span style="color:#3b82f6">HTTP & CORS (Tầng Ứng dụng):</span> trình duyệt tải React từ Static Site, sau đó gửi `POST /api/detect/image` (`multipart/form-data`) sang origin Backend; Render edge proxy giải mã TLS rồi chuyển tiếp nội bộ vào container FastAPI lắng nghe `0.0.0.0:$PORT`, chạy `yolo11n.pt` và trả JSON kèm header `Access-Control-Allow-Origin`.
4. <span style="color:#3b82f6">Phút 6–8 (Đối chiếu `week2.pcapng` vs `week3.pcapng` & Giới hạn thực tế kèm con số):</span>
   - So sánh trực tiếp: ở `week2.pcapng` (mạng nội bộ Docker), HTTP POST chứa ảnh `20233723_test.jpg` và JSON đi ở dạng rõ (plaintext); sang `week3.pcapng` (Cloud HTTPS), kẻ nghe lén chỉ thấy IP/cổng, truy vấn DNS, tên miền `SNI` trong `ClientHello` và kích thước/thời điểm gói — toàn bộ nội dung ảnh, URL path và kết quả JSON đã được mã hóa.
   - Nêu con số giới hạn thực tế: upload `20 MB` qua đường `10 Mb/s` mất `~16s` (so với `1.6s` ở `100 Mb/s`); gói Render Free chỉ có `512 MB RAM`, `0.1 vCPU`, cold start làm tăng mạnh giai đoạn TTFB (`time_starttransfer - time_appconnect`); hướng cải tiến: export `ONNX INT8`, xử lý video bất đồng bộ và nén ảnh phía client.
5. <span style="color:#3b82f6">Phút 8–10 (Hỏi đáp với giảng viên).</span>

---

## 2. Bộ câu hỏi phản biện thường gặp

- <span style="color:#3b82f6">Vì sao khi tắt CORS ở Tuần 1, log backend vẫn báo `200 OK` mà web báo lỗi?</span>
  Vì CORS do trình duyệt thực thi sau khi nhận response để bảo vệ người dùng (Same-Origin Policy). Với simple request (`multipart/form-data`), request vẫn tới server và server xử lý xong trả `200 OK`, nhưng trình duyệt thấy thiếu `Access-Control-Allow-Origin` nên chặn JS đọc dữ liệu.
- <span style="color:#3b82f6">Vì sao Tuần 2 dùng `nginx` thì hết lỗi CORS, nhưng lên Tuần 3 (Render) lại cần bật lại CORS?</span>
  Code React luôn chạy trong trình duyệt người dùng. Ở Tuần 2, trình duyệt chỉ gọi một origin duy nhất `http://localhost:8080` (cả trang tĩnh và `/api/`), sau đó `nginx` chuyển tiếp server-to-server sang `http://backend:8000` nên không vi phạm Same-Origin. Lên Tuần 3, Static Site và Web Service nằm ở 2 tên miền HTTPS khác nhau → lại trở thành cross-origin nên backend bắt buộc trả header `Access-Control-Allow-Origin` đúng domain frontend.
- <span style="color:#3b82f6">Nếu đổi backend trong Docker sang lắng nghe `127.0.0.1:8000` thì chuyện gì xảy ra?</span>
  Health check chạy <span style="color:#3b82f6">bên trong</span> chính container backend (`127.0.0.1:8000/health`) vẫn có thể báo `healthy`, nhưng container `frontend` (nginx) gọi tới IP bridge `backend:8000` sẽ bị từ chối kết nối (`Connection refused` / `502 Bad Gateway`) vì socket chỉ mở trên giao diện loopback riêng của container backend.
- <span style="color:#3b82f6">Khởi động nguội (cold start) trên Render làm chậm bước nào trong `curl -w`?</span>
  Không làm chậm DNS, TCP hay TLS (vì các bước này kết nối tới edge proxy luôn bật của Render). Cold start làm tăng vọt thời gian chờ server phản hồi byte đầu tiên (`TTFB = time_starttransfer - time_appconnect`) vì Render phải khởi chạy lại container và nạp mô hình `yolo11n.pt`.
