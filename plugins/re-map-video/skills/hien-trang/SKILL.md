---
name: hien-trang
description: Làm video Hiện trạng BĐS: ảnh chụp thực tế, mặt bằng lô đất vẽ theo ngang × dài + hướng + đường trước nhà, diện tích, hiện trạng, điện nước, ngập. Video 9:16 dạng thẻ thông tin trên nền ảnh vệ tinh của BĐS, mỗi tập ~60s, số liệu lấy từ hồ sơ BĐS (ho-so.json) kèm nguồn, không bịa số. Trigger: /re-map-video:hien-trang [đường dẫn ho-so.json] [tập]
---

# hien-trang — Hiện trạng lô đất / căn

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Đọc `$LIB/CHUNG.md` trước (nguyên tắc, lời thoại, render). Chưa có `ho-so.json` thì làm theo skill `ho-so` trước.

1. `python3 -I "$LIB/hoso.py" check ho-so.json hien-trang` → thiếu bắt buộc thì hỏi sale (`hoso.py ask ho-so.json hien-trang`).
2. Các tập: `python3 -I "$LIB/cards.py" taps hien-trang`. Lên tập: `python3 -I "$LIB/cards.py" plan ho-so.json hien-trang <thu-muc> [--tap <id>]` (mặc định tất cả tập đủ dữ liệu).
3. Sửa `scenes.json` nếu cần (tiêu đề, câu sub). Viết `vo_lines.json` + sinh giọng theo CHUNG.md.
4. `python3 -I "$LIB/cards.py" make <thu-muc>/hien-trang-<tap>` → lint → snapshot → render một lần ra thẳng `_fhd.mp4` (CHUNG.md bước 6).

Ghi chú: mặt bằng là hình minh hoạ theo kích thước, video tự ghi "không phải bản vẽ đo đạc". Căn hộ không vẽ mặt bằng lô (và **không bao giờ đưa mặt bằng căn hộ**). Tập `tong-quan` mạnh nhất khi có 2–4 ảnh thật trong `hien_trang.anh`.
