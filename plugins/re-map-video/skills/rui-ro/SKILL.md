---
name: rui-ro
description: Làm video Rủi ro và hạn chế BĐS: hạn chế sale khai báo + hạn chế tự rút từ hồ sơ (đường hẹp, ngập, chưa có sổ, thế chấp, quy hoạch, giá cao hơn khu vực, hạ tầng mới đề xuất), xếp mức thấp/vừa/cao. Video 9:16 dạng thẻ thông tin trên nền ảnh vệ tinh của BĐS, mỗi tập ~60s, số liệu lấy từ hồ sơ BĐS (ho-so.json) kèm nguồn, không bịa số. Trigger: /re-map-video:rui-ro [đường dẫn ho-so.json] [tập]
---

# rui-ro — Rủi ro và hạn chế

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Đọc `$LIB/CHUNG.md` trước (nguyên tắc, lời thoại, render). Chưa có `ho-so.json` thì làm theo skill `ho-so` trước.

1. `python3 -I "$LIB/hoso.py" check ho-so.json rui-ro` → thiếu bắt buộc thì hỏi sale (`hoso.py ask ho-so.json rui-ro`).
2. Các tập: `python3 -I "$LIB/cards.py" taps rui-ro`. Lên tập: `python3 -I "$LIB/cards.py" plan ho-so.json rui-ro <thu-muc> [--tap <id>]` (mặc định tất cả tập đủ dữ liệu).
3. Sửa `scenes.json` nếu cần (tiêu đề, câu sub). Viết `vo_lines.json` + sinh giọng theo CHUNG.md.
4. `python3 -I "$LIB/cards.py" make <thu-muc>/rui-ro-<tap>` → lint → snapshot → render → nén.

Ghi chú: tối đa 3 hạn chế mỗi cảnh, 6 mỗi tập; nhiều hơn tự ra tập `rui-ro-2`. Không giảm nhẹ mức rủi ro theo ý sale.
