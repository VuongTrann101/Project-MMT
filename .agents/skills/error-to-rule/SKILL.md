---
name: error-to-rule
description: >-
  Use this skill whenever an error is resolved or a practical lesson is learned
  in Project MMT to immediately record a concise rule in AGENTS.md so future
  sessions retain the knowledge and do not repeat the mistake.
---

# Quy trình biến lỗi và kinh nghiệm thành quy tắc (`error-to-rule`)

Mỗi khi gặp lỗi thực tế hoặc rút ra kinh nghiệm mới trong quá trình xây dựng ứng dụng YOLO, đóng gói Docker, bắt gói mạng hoặc triển khai Render, sau khi khắc phục xong phải ghi ngay thành 1 quy tắc ngắn (1–2 dòng hành động cụ thể) vào mục 3 của `AGENTS.md` (hoặc `AGENTS.md` thư mục con nếu chỉ áp dụng cục bộ).

## Quy trình 3 bước

1. <span style="color:#3b82f6">Xác định lỗi hoặc kinh nghiệm:</span> Ghi nhận rõ triệu chứng, câu lệnh/file liên quan và nguyên nhân gốc.
2. <span style="color:#3b82f6">Chưng cất thành 1 gạch đầu dòng hành động:</span> Nêu rõ cần làm gì hoặc tránh làm gì trong 1–2 dòng, không trùng lặp với quy tắc cũ.
3. <span style="color:#3b82f6">Cập nhật và commit gọn:</span> Lưu vào `AGENTS.md` đúng định dạng highlight xanh `<span style="color:#3b82f6">...</span>` và tách commit gọn cho cập nhật quy tắc.
