---
name: ha-tang
description: Làm video Hạ tầng và quy hoạch quanh BĐS (9:16, ~60s/tập) - vẽ từng tuyến đường, metro, cầu, cao tốc trên bản đồ vệ tinh, tô màu theo 4 trạng thái (đã hoàn thành / đang thi công / đã phê duyệt / mới đề xuất), mốc dự kiến, khoảng cách tới BĐS, chú giải, nguồn từng công trình. Trigger: /re-map-video:ha-tang [ho-so.json]
---

# ha-tang — Hạ tầng và quy hoạch

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Đọc `$LIB/CHUNG.md` trước.

1. `ho-so.ha_tang` trống → tra cứu (WebSearch, ưu tiên tin trong 6 tháng gần nhất, cổng thông tin nhà nước / báo lớn) các công trình giao thông trong ~15 km. Mỗi công trình:
   `{"ten": "Vành đai 3", "trang_thai": "xong|thi-cong|phe-duyet|de-xuat", "nam": "…" (nếu xong), "du_kien": "…", "nguon": "<link>", "ghi": "…"}`
   - Phân biệt chặt: `phe-duyet` = đã có quyết định / nghị quyết chủ trương đầu tư nhưng chưa khởi công; `de-xuat` = mới nằm trong quy hoạch / đề xuất. Nguồn lệch nhau → chọn trạng thái thấp hơn, ghi lý do vào `ghi`.
   - Hình tuyến: `python3 -I "$LIB/osm.py" duong <lat> <lon> "<tên>"` → `"osm": ["way/…"]`; hoặc `"tim": "<regex tên>"`, `"loc": "way[\"railway\"=\"subway\"]"` (+ `"r": mét`). Không có trên OSM → không đưa vào video (không tự vẽ tuyến ước chừng), báo người dùng.
2. `python3 -I "$LIB/map2d.py" plan ho-so.json ha-tang <thu-muc>` → tối đa 5 công trình mỗi tập, xếp theo trạng thái.
3. Lời thoại: nói trạng thái trước, mốc thời gian sau, không nói "sắp có" với công trình mới đề xuất. Rồi `make` → lint → snapshot → render một lần ra thẳng `_fhd.mp4` (CHUNG.md bước 6).

Khoảng cách là đường chim bay tới điểm gần nhất của tuyến (với metro là tới đường ray, không phải tới ga; muốn nói ga thì dùng `re-map-video`).
