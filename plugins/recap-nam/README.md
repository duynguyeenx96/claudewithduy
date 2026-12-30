# Recap Năm

Video recap một năm, dọc 9:16, dựng trong Claude Code. Claude đọc memory và lịch sử project để nhớ lại bạn đã làm gì, đưa 2-3 kịch bản và nhạc cho bạn chọn, chốt xong mới dựng.

## Cài

```
/plugin marketplace add duynguyeenx96/claudewithduy
/plugin install recap-nam@claudewithduy
```

Máy cần Python 3.9+, FFmpeg và Node 22+.

## Dùng

Gõ `/recap-nam:recap-nam`, hoặc nói "làm video recap 2026 cho mình".

1. Claude đọc memory và quét project trong năm: tên thư mục, tiêu đề README, ngày commit, ảnh có sẵn. Không đọc nhật ký chat, thư viện ảnh hay email.
2. Bạn chọn kịch bản và nhạc. Có 3 bản nhạc tự tạo (house, lofi, phonk) nếu bạn chưa có file.
3. Claude gom ảnh, thiếu cái nào thì hỏi cái đó. Bạn duyệt danh sách ảnh.
4. Dựng và xuất MP4.

Muốn sửa thì nói: "đổi chữ tháng 4", "bỏ mốc tháng 7", "app này cho zoom ra để thấy cả màn hình", "đổi sang nhạc này".

Memory chưa có gì cũng làm được: Claude hỏi bạn 5 việc nhớ nhất trong năm.
