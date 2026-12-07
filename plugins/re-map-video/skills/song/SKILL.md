---
name: song
description: Làm video Môi trường sống quanh BĐS (9:16, ~60s/tập) từ dữ liệu OpenStreetMap - đếm trường học, y tế, chợ siêu thị, ngân hàng, công viên, quán ăn trong 1 và 3 km trên bản đồ vệ tinh; khoảng cách tới KCN/nhà máy, bãi rác, trạm xử lý, nghĩa trang; cây xanh; ghi nhận dân cư, an ninh, tiếng ồn của sale. Trigger: /re-map-video:song [ho-so.json]
---

# song — Môi trường sống

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Đọc `$LIB/CHUNG.md` trước. Cần `ho-so.json` có `vi_tri.center` (skill `ho-so`).

1. `python3 -I "$LIB/map2d.py" plan ho-so.json song <thu-muc>` → 2 tập: `song-tien-ich` (6 nhóm tiện ích + bảng tổng) và `song-moi-truong` (điểm trừ + cây xanh + ghi nhận của sale nếu có `song.*`). Tra Overpass mất 10–60s; Overpass báo bận thì chờ rồi chạy lại.
2. Nhóm nhiều điểm (> 10) chỉ nêu **số lượng**, không chấm từng vị trí. Nhóm ít mới chấm điểm và ghi tên điểm gần nhất.
3. Xem `scenes.json` trước khi dựng: tên điểm OSM có thể là tên tiếng Anh hoặc thiếu; điểm trừ (KCN, bãi rác) phải kiểm lại bằng ảnh vệ tinh hoặc tìm kiếm, sai thì bỏ cảnh đó. Số đếm là "ít nhất" (OSM có thể thiếu), video đã ghi.
4. Lời thoại (CHUNG.md), rồi `python3 -I "$LIB/map2d.py" make <thu-muc>/song-<tap>` → lint → snapshot → render → nén.

Không nói "an ninh tốt", "yên tĩnh" nếu không có ghi nhận thực tế của sale trong `song.*`.
