---
name: song
description: Làm video Môi trường sống quanh BĐS (9:16, ~60s/tập) từ dữ liệu OpenStreetMap - đếm trường học, y tế, chợ siêu thị, ngân hàng, công viên, quán ăn trong 1 và 3 km trên bản đồ vệ tinh; không gian xanh; ghi nhận dân cư, an ninh của sale. Trigger: /re-map-video:song [ho-so.json]
---

# song — Môi trường sống

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Đọc `$LIB/CHUNG.md` trước. Cần `ho-so.json` có `vi_tri.center` (skill `ho-so`).

1. `python3 -I "$LIB/map2d.py" plan ho-so.json song <thu-muc>` → 2 tập: `song-tien-ich` (6 nhóm tiện ích + bảng tổng) và `song-xanh` (công viên, sân chơi trong 1 km + ghi nhận của sale nếu có `song.*`; không có cả hai thì bỏ tập). Tra Overpass mất 10–60s; Overpass báo bận thì chờ rồi chạy lại.
2. Nhóm nhiều điểm (> 10) chỉ nêu **số lượng**, không chấm từng vị trí. Nhóm ít mới chấm điểm và ghi tên điểm gần nhất.
3. Xem `scenes.json` trước khi dựng: tên điểm OSM có thể là tên tiếng Anh hoặc thiếu, sửa lại tên thật hoặc bỏ nhãn. Số đếm là "ít nhất" (OSM có thể thiếu), video đã ghi.
4. Lời thoại (CHUNG.md), rồi `python3 -I "$LIB/map2d.py" make <thu-muc>/song-<tap>` → lint → snapshot → render một lần ra thẳng `_fhd.mp4` (CHUNG.md bước 6).

Không nói "an ninh tốt", "yên tĩnh" nếu không có ghi nhận thực tế của sale trong `song.*`. Không làm cảnh khoảng cách tới KCN, bãi rác, nghĩa trang (CHUNG.md: không liệt kê điểm trừ).
