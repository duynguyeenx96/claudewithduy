# Auto Caption

Phụ đề tự động cho video người nói, chạy trong Claude Code. Đưa video (hoặc file .srt) vào, Whisper (trình nghe giọng nói mã nguồn mở) chép lại lời, Claude chia từng màn vài chữ cho bạn duyệt, rồi ghép phụ đề lên video: chữ đang nói sáng lên, con số và tên riêng tự to hơn.

## Cài

```
/plugin marketplace add duynguyeenx96/claudewithduy
/plugin install auto-caption@claudewithduy
```

Máy cần Python 3.9+ và FFmpeg.

Cấu hình: tối thiểu CPU 4 nhân, RAM 8 GB, ổ trống 1 GB (Whisper khoảng 500 MB, tải một lần); khuyến nghị Mac chip M1 trở lên hoặc CPU 8 nhân, RAM 16 GB. Không cần card đồ hoạ. Trên MacBook M1 Pro 16 GB, clip 18,7 giây mất 6,6 giây nghe lời và 12 giây dựng phụ đề. Kiểm tra bằng cách nói với Claude "kiểm tra máy cho auto caption", hoặc chạy `python3 scripts/auto_caption.py doctor`.

## Dùng

Nói bình thường: "làm phụ đề cho video này", "đây là file .srt, ghép phụ đề lên video giúp mình", "đổi chữ đang nói sang màu hồng, bỏ nảy", "tô nền vàng sau chữ đang nói", "lưu kiểu này tên là kenh-minh".

4 kiểu phụ đề thường: tự nhiên (mặc định), vàng nảy, nền màu, hộp tối. Chỉnh được màu chữ, màu chữ đang nói, viền, nền, nảy, cỡ chữ, số chữ mỗi màn, vị trí, viết hoa.

12 mẫu chữ phối 2 font: chữ chính đi với một chữ viết tay, màu ánh kim, chia theo ngành (người nói, bất động sản, thời trang, đồ ăn, đám cưới, làm đẹp). Nói "cho mình xem mẫu chữ", Claude xuất một ảnh có đánh số, đặt sẵn trên khung hình và câu nói trong video của bạn; bạn chọn số nào thì cả video theo mẫu đó. Muốn đổi kiểu theo từng câu thì nói "trộn mẫu ngành bất động sản".

## Tự chỉnh thêm bằng Claude của bạn

- **Đổi kiểu, không đụng code:** nói với Claude màu, viền, nền, cỡ chữ, font bạn muốn ("dùng font này: ~/Fonts/abc.ttf"). Font thiếu dấu tiếng Việt sẽ bị báo trước khi dựng. Nói "lưu kiểu này tên …" để dùng lại; kiểu đã lưu nằm ở `~/.claudewithduy/`, cập nhật plugin không mất.
- **Thêm tính năng:** plugin chỉ gồm `SKILL.md` và một file Python, giấy phép MIT. Bảo Claude "chép plugin auto-caption ra để mình sửa riêng" rồi nhờ nó thêm thứ bạn cần. Đừng sửa thẳng bản cài từ marketplace, vì lần cập nhật sau sẽ ghi đè.

## Dùng chung với Cắt thô và FX Pack

Các plugin nối với nhau qua file `<video>.words.json`, nên lời chỉ nghe một lần: Cắt thô → Auto Caption → FX Pack. Mỗi plugin vẫn chạy được một mình.
