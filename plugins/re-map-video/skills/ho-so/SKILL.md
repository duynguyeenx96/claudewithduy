---
name: ho-so
description: Lập hồ sơ BĐS (ho-so.json) theo 15 câu hỏi người mua cần được trả lời - vị trí, hiện trạng, pháp lý, giá, vay, khai thác, so sánh giá, hạ tầng, rủi ro - mỗi số ghi nguồn; rồi báo tuyến video nào làm được, thiếu câu nào. Dùng trước khi làm các video Bất động sản (hiện trạng, pháp lý, tài chính, so sánh giá, rủi ro, môi trường sống, hạ tầng). Trigger: /re-map-video:ho-so [tên BĐS | link Google Maps | file thông tin sale gửi]
---

# ho-so — hồ sơ BĐS dùng chung cho mọi tuyến video

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Đọc `$LIB/CHUNG.md` (nguyên tắc nội dung, các tuyến và tập).

1. Tạo: `python3 -I "$LIB/hoso.py" new ho-so.json --ten "<tên>" --loai can-ho|dat-nen|nha-pho|du-an` (đặt trong `bds/<slug>/`, hỏi nếu người dùng muốn chỗ khác).
2. Toạ độ: link Google Maps → `python3 -I "${CLAUDE_SKILL_DIR}/../re-map-video/scripts/resolve.py" "<link>"` → `vi_tri.center` với `"nguon": "ban-do"`.
3. Điền từ tài liệu người dùng đưa (tin rao, ảnh sổ, bảng giá, chính sách). Mỗi giá trị lá: `{"v": …, "nguon": "so|cdt|sale|bao|minh-hoa", "ghi": "…"}`; nguồn báo thì thêm `"url"`. Ảnh chụp thực tế: chép vào `bds/<slug>/anh/`, khai `hien_trang.anh: [{"src": "…", "cap": "Mặt tiền nhìn từ đường"}]`.
4. Hỏi phần còn thiếu: `python3 -I "$LIB/hoso.py" ask ho-so.json <tuyen>` in câu hỏi đúng thứ tự. Gom câu hỏi lại hỏi một lần, không hỏi từng câu.
   - Không tự đoán pháp lý, giá, lãi suất, tình trạng ngập. Sale không biết thì để trống: cảnh đó bị bỏ.
   - `ha_tang`: tự tra (WebSearch) các dự án giao thông trong khoảng 15 km, ghi `trang_thai` đúng 1 trong 4 (`xong`, `thi-cong`, `phe-duyet`, `de-xuat`) theo nguồn mới nhất, kèm `nguon` là link. Nguồn lệch nhau thì chọn trạng thái thấp hơn và ghi `ghi`. Tìm hình tuyến: `python3 -I "$LIB/osm.py" duong <lat> <lon> "<tên>"` → `osm: ["way/…"]`, hoặc `tim` (tên) / `loc` (bộ lọc Overpass).
   - `rui_ro`: hỏi sale các hạn chế họ biết; skill `rui-ro` còn tự rút thêm hạn chế từ chính hồ sơ.
5. Báo kế hoạch: `python3 -I "$LIB/hoso.py" check ho-so.json` → bảng tuyến nào LÀM ĐƯỢC, mỗi tuyến ra mấy tập (xem bảng trong CHUNG.md). Gợi ý lịch đăng: mỗi ngày một tập, mở đầu bằng vị trí, xen kẽ tập "để ở" (sống, hiện trạng) và "đầu tư" (so sánh, tài chính), luôn có tập rủi ro.

15 câu cốt lõi (hồ sơ phải trả lời được càng nhiều càng tốt): nằm chính xác ở đâu · tới tiện ích quan trọng bao xa · hiện trạng thực tế · diện tích, kích thước, hình dáng · đường và hạ tầng hiện tại · pháp lý · dân cư · tiện ích xung quanh · giá tổng và giá/m² · chi phí thực tế để sở hữu · xây dựng / khai thác vào việc gì · quy hoạch, hạ tầng tương lai · giá so với khu vực · thanh khoản, tiềm năng · hạn chế và rủi ro.
