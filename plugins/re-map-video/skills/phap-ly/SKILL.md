---
name: phap-ly
description: Làm video Pháp lý BĐS theo loại - căn hộ dự án: đã xây chưa, quy hoạch 1/500, giấy phép, ký hợp đồng mua bán hay booking, khi nào ký HĐMB, bàn giao, ra sổ (đã ở thì sổ hồng); nhà đất: sổ hồng thế nào, loại đất, thời hạn, diện tích trên sổ, sang tên. Video 9:16 dạng thẻ thông tin, mỗi tập ~60s, số liệu lấy từ hồ sơ BĐS (ho-so.json) kèm nguồn, không bịa số. Trigger: /re-map-video:phap-ly [đường dẫn ho-so.json] [tập]
---

# phap-ly — Pháp lý

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Đọc `$LIB/CHUNG.md` trước (nguyên tắc, lời thoại, render). Chưa có `ho-so.json` thì làm theo skill `ho-so` trước.

1. `python3 -I "$LIB/hoso.py" check ho-so.json phap-ly` → thiếu bắt buộc thì hỏi sale (`hoso.py ask ho-so.json phap-ly`).
2. Các tập: `python3 -I "$LIB/cards.py" taps phap-ly`. Lên tập: `python3 -I "$LIB/cards.py" plan ho-so.json phap-ly <thu-muc> [--tap <id>]` (mặc định tất cả tập đủ dữ liệu).
3. Sửa `scenes.json` nếu cần (tiêu đề, câu sub). Viết `vo_lines.json` + sinh giọng theo CHUNG.md.
4. `python3 -I "$LIB/cards.py" make <thu-muc>/phap-ly-<tap>` → lint → snapshot → render một lần ra thẳng `_fhd.mp4` (CHUNG.md bước 6).

Tập theo `loai` trong hồ sơ:
- **Căn hộ / dự án** (`can-ho`, `du-an`):
  - Chưa bàn giao → tập `lo-trinh`:
    - Thẻ giấy tờ dự án: tình trạng xây dựng, quy hoạch 1/500, giấy phép xây dựng (hoặc miễn phép), ký hợp đồng mua bán hay booking, ngân hàng bảo lãnh.
    - Dòng thời gian: booking → ký HĐMB (`du_an.ky_hdmb`) → bàn giao → ra sổ.
  - Đã bàn giao, đã vào ở (`du_an.tinh_trang` bắt đầu `da-ban-giao`) → tập `so-hong`: sổ hồng dự án, sổ của căn, thời hạn, sang tên.
  - Các trường này là cấp dự án (`du_an.*`): tra-cuu điền được từ tài liệu chủ đầu tư.
- **Nhà đất** (`dat-nen`, `nha-pho`): `giay-to` (sổ hồng thế nào: loại sổ, sổ riêng, loại đất, thời hạn, diện tích trên sổ) và `sang-ten` (được xây, quy hoạch, thế chấp, sang tên, thủ tục).

Trạng thái mỗi dòng: ✓ đã có, → đang tới / dự kiến, ! cần kiểm, ? chưa rõ. Đây là video tư vấn bán hàng: kể lộ trình theo hướng mua sớm được giá đầu, không làm cảnh "điểm vướng". Ghi chú nội bộ (cần sale xác nhận…) để ở khoá `"kiem"`, không ở `"ghi"` (ghi hiện lên video).
