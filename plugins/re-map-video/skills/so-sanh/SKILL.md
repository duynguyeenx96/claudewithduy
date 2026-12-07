---
name: so-sanh
description: Làm video So sánh giá và Phân tích đầu tư BĐS: giá/m² so với các căn tương tự và mặt bằng khu vực, chênh lệch %, tỷ suất cho thuê, thu chi một năm, lịch sử giá, thanh khoản. Video 9:16 dạng thẻ thông tin trên nền ảnh vệ tinh của BĐS, mỗi tập ~60s, số liệu lấy từ hồ sơ BĐS (ho-so.json) kèm nguồn, không bịa số. Trigger: /re-map-video:so-sanh [đường dẫn ho-so.json] [tập]
---

# so-sanh — So sánh giá và đầu tư

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Đọc `$LIB/CHUNG.md` trước (nguyên tắc, lời thoại, render). Chưa có `ho-so.json` thì làm theo skill `ho-so` trước.

1. `python3 -I "$LIB/hoso.py" check ho-so.json so-sanh` → thiếu bắt buộc thì hỏi sale (`hoso.py ask ho-so.json so-sanh`).
2. Các tập: `python3 -I "$LIB/cards.py" taps so-sanh`. Lên tập: `python3 -I "$LIB/cards.py" plan ho-so.json so-sanh <thu-muc> [--tap <id>]` (mặc định tất cả tập đủ dữ liệu).
3. Sửa `scenes.json` nếu cần (tiêu đề, câu sub). Viết `vo_lines.json` + sinh giọng theo CHUNG.md.
4. `python3 -I "$LIB/cards.py" make <thu-muc>/so-sanh-<tap>` → lint → snapshot → render một lần ra thẳng `_fhd.mp4` (CHUNG.md bước 6).

Ghi chú: cần ≥ 3 căn so sánh có nguồn (tin đăng / giao dịch có ngày). Lịch sử giá chỉ dùng khi có nguồn; video tự ghi "giá quá khứ không bảo đảm tương lai". Không hứa lợi nhuận.
