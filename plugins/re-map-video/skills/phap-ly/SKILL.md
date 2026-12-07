---
name: phap-ly
description: Làm video Pháp lý BĐS: loại sổ, sổ riêng/chung, loại đất, thời hạn, diện tích trên sổ, quy hoạch, tranh chấp, thế chấp, sang tên. Video 9:16 dạng thẻ thông tin trên nền ảnh vệ tinh của BĐS, mỗi tập ~60s, số liệu lấy từ hồ sơ BĐS (ho-so.json) kèm nguồn, không bịa số. Trigger: /re-map-video:phap-ly [đường dẫn ho-so.json] [tập]
---

# phap-ly — Pháp lý

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Đọc `$LIB/CHUNG.md` trước (nguyên tắc, lời thoại, render). Chưa có `ho-so.json` thì làm theo skill `ho-so` trước.

1. `python3 -I "$LIB/hoso.py" check ho-so.json phap-ly` → thiếu bắt buộc thì hỏi sale (`hoso.py ask ho-so.json phap-ly`).
2. Các tập: `python3 -I "$LIB/cards.py" taps phap-ly`. Lên tập: `python3 -I "$LIB/cards.py" plan ho-so.json phap-ly <thu-muc> [--tap <id>]` (mặc định tất cả tập đủ dữ liệu).
3. Sửa `scenes.json` nếu cần (tiêu đề, câu sub). Viết `vo_lines.json` + sinh giọng theo CHUNG.md.
4. `python3 -I "$LIB/cards.py" make <thu-muc>/phap-ly-<tap>` → lint → snapshot → render → nén.

Ghi chú: mỗi dòng có trạng thái (✓ ổn / ! cần kiểm / ✕ rủi ro / ? chưa rõ) suy từ giá trị. Video kết bằng lời nhắc khách tự đối chiếu sổ gốc, không khẳng định thay cơ quan nhà nước.
