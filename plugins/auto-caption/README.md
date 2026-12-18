# Auto Caption

Phụ đề tự động cho video người nói, chạy trong Claude Code. Đưa video (hoặc file .srt) vào, Claude nghe lời, chia từng màn vài chữ cho bạn duyệt, rồi ghép phụ đề lên video: chữ đang nói sáng lên, con số và tên riêng tự to hơn.

## Cài

```
/plugin marketplace add duynguyeenx96/claudewithduy
/plugin install auto-caption@claudewithduy
```

Máy cần Python 3.9+ và FFmpeg. Kiểm tra bằng cách nói với Claude "kiểm tra máy cho auto caption", hoặc chạy `python3 scripts/auto_caption.py doctor`.

## Dùng

Nói bình thường: "làm phụ đề cho video này", "đây là file .srt, ghép phụ đề lên video giúp mình", "đổi chữ đang nói sang màu hồng, bỏ nảy", "tô nền vàng sau chữ đang nói", "lưu kiểu này tên là kenh-minh".

4 kiểu có sẵn: tự nhiên (mặc định), vàng nảy, nền màu, hộp tối. Chỉnh được màu chữ, màu chữ đang nói, viền, nền, nảy, cỡ chữ, số chữ mỗi màn, vị trí, viết hoa.

## Tự chỉnh thêm bằng Claude của bạn

- **Đổi kiểu, không đụng code:** nói với Claude màu, viền, nền, cỡ chữ, font bạn muốn ("dùng font này: ~/Fonts/abc.ttf"). Font thiếu dấu tiếng Việt sẽ bị báo trước khi dựng. Nói "lưu kiểu này tên …" để dùng lại; kiểu đã lưu nằm ở `~/.claudewithduy/`, cập nhật plugin không mất.
- **Thêm tính năng:** plugin chỉ gồm `SKILL.md` và một file Python, giấy phép MIT. Bảo Claude "chép plugin auto-caption ra để mình sửa riêng" rồi nhờ nó thêm thứ bạn cần. Đừng sửa thẳng bản cài từ marketplace, vì lần cập nhật sau sẽ ghi đè.

## Dùng chung với Cắt thô và FX Pack

Các plugin nối với nhau qua file `<video>.words.json`, nên lời chỉ nghe một lần: Cắt thô → Auto Caption → FX Pack. Mỗi plugin vẫn chạy được một mình.
