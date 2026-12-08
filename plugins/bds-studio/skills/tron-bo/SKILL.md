---
name: tron-bo
description: Làm trọn bộ video BĐS một phát từ ho-so.json đã lập (thường sau tra-cuu) - kiểm tuyến nào đủ dữ liệu, lên tập, viết lời thoại, sinh giọng, dựng, kiểm, render từng tập, cuối cùng gom thành thư mục giao (đánh số theo thứ tự xem, ảnh bìa, noi-dung.txt). Trigger: /bds-studio:tron-bo [đường dẫn ho-so.json]
---

# tron-bo — trọn bộ video từ một hồ sơ

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`, `SKILLS="${CLAUDE_SKILL_DIR}/.."`. Đọc `$LIB/CHUNG.md` trước: mọi tập vẫn theo đúng nguyên tắc ở đó (không bịa số, hook không hỏi, `vo` viết như phụ đề, không nói rủi ro, không hứa mốc chưa có).

Đầu vào: `ho-so.json` (mặc định tìm `bds/*/ho-so.json` trong thư mục hiện tại; có nhiều thì hỏi). Chưa có hồ sơ thì chạy skill `tra-cuu` (có thư mục tài liệu dự án) hoặc `ho-so` trước. Thư mục tập: `OUT=<thư mục chứa ho-so.json>/out`.

Chạy một mạch, không dừng hỏi giữa các tập. Chỉ dừng khi cả bộ không làm được gì, hoặc thiếu toạ độ dự án.

## 1. Kế hoạch

`python3 -I "$LIB/hoso.py" check ho-so.json` → danh sách tuyến `[LÀM ĐƯỢC]`. In bảng kế hoạch ngắn (tuyến → các tập, theo `python3 -I "$LIB/cards.py" taps <tuyen>`), ghi rõ tuyến bỏ qua và thiếu gì. Rồi làm tiếp ngay.

## 2. Làm từng tuyến, theo thứ tự này

1. `vi-tri`: làm theo `$SKILLS/vi-tri/SKILL.md`, đặt project tại `$OUT/vi-tri`, lấy tên, toạ độ, ảnh phối cảnh (`phoi_canh`) từ hồ sơ; chế độ âm thanh AI voice. Căn hộ dự án đã có tập `hien-trang` quy mô thì không làm thêm bản quy mô 3D.
2. Tuyến thẻ và bản đồ 2D, mỗi tuyến làm theo `$SKILLS/<tuyen>/SKILL.md` với `<thu-muc>` = `$OUT`: `hien-trang`, `song`, `ha-tang`, `phap-ly`, `tai-chinh`, `so-sanh`.
3. `tong-quan` **cuối cùng** (`$SKILLS/tong-quan/SKILL.md`): nó tóm lại số của các tập trên, lấy đúng số đã dùng (khoảng cách cùng số với tập vị trí).

Với mỗi tập (CHUNG.md bước 2–6): `plan` → sửa tiêu đề intro thành hook → viết lại toàn bộ `vo` (xoá `vo_nhap`) → `make` → `lint` 0 lỗi → `snapshot` giữa mỗi cảnh và xem contact sheet (chữ tràn, đè, số sai thì sửa rồi làm lại) → render một lần ra `$OUT/<tap>/renders/<slug>_<tap>_fhd.mp4`.
Tên mới chưa có trong `~/.zerotts/voice_dict.json`: nghe lại câu đó bằng Whisper, đọc sai thì thêm cách đọc vào dict rồi sinh lại câu đó.
Một tập lỗi mà sửa 2 lần không được thì bỏ tập đó, ghi lại lý do, làm tiếp tập khác.

## 3. Gom thư mục giao

`python3 -I "$LIB/giao.py" ho-so.json "$OUT"` → `<thư mục hồ sơ>/giao/<TenDuAn>-video/`: video đánh số theo thứ tự xem (giới thiệu dự án, chủ đầu tư, vị trí, quy mô, tiện ích, sống xanh, hạ tầng, pháp lý, thanh toán, vay, đầu tư…), ảnh bìa nhúng trong mp4 + `cover/*.jpg`, `noi-dung.txt` (lời thoại + nguồn từng tập). Chạy lại an toàn sau khi sửa một tập.

## 4. Báo lại

Đường dẫn thư mục giao (không tự mở), số video và tổng thời lượng, tập bỏ qua kèm lý do, và các điểm cần sale xác nhận trước khi đăng (số lấy từ web chưa kiểm, danh sách đọc từ ảnh, cam kết của chủ đầu tư).
