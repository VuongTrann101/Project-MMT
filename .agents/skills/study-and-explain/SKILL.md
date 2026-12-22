---
name: study-and-explain
description: >-
  Use this skill when preparing explanations, network analysis answers, or
  10-minute demo defense scripts for Project MMT so every technical claim is
  grounded in real command outputs and packet captures.
---

# Quy trình giải thích & chuẩn bị demo Mạng máy tính (`study-and-explain`)

## Quy tắc giải thích

1. <span style="color:#3b82f6">Giải thích từ bản chất cho người mới:</span> Bắt đầu bằng cơ chế cốt lõi và ẩn dụ dễ hiểu bằng tiếng Việt, sau đó mới đi vào chi tiết header, gói tin và dòng lệnh.
2. <span style="color:#3b82f6">Bám sát bằng chứng thật của dự án:</span> Mọi câu trả lời trong `NETWORK.md` và `docs/demo-guide.md` phải trích đúng output lệnh (`curl`, `ss`, `dig`, `iptables`, `docker network inspect`) và số hiệu gói tin từ `network/week2.pcapng`, `network/week3.pcapng`.
3. <span style="color:#3b82f6">Chỉ rõ từng tầng mạng:</span> Khi lần theo đường đi một request từ trình duyệt tới YOLO, luôn phân tách rõ tầng Liên kết (bridge Docker), tầng Mạng (IP private, NAT/DNAT), tầng Giao vận (TCP 3-way handshake, port), tầng Bảo mật (TLS 1.3, SNI, ALPN) và tầng Ứng dụng (DNS, HTTP, CORS, reverse proxy).
4. <span style="color:#3b82f6">Định lượng rõ giới hạn thực tế:</span> Luôn nêu con số thật đo được (thời gian upload, thời gian suy luận YOLO, độ trễ cold start, mức RAM dưới 512 MB) kèm hướng cải tiến khả thi.
