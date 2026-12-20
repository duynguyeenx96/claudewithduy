# Chuẩn hoá giọng

Kéo thả video vào trình duyệt, nhận file đã chuẩn hoá về -16 LUFS (ffmpeg `loudnorm` đo 2 lượt). Tuỳ chọn **làm ấm giọng** (nhẹ / dày) cho giọng thu bằng mic cài áo nghe mỏng: thêm thân 150–260 Hz, bớt chói 3–3.5 kHz, nén nhẹ. Ngược lại, giọng trầm sẵn nghe ù, đục thì chọn **làm sáng** (nhẹ / rõ): bớt ù 150–400 Hz, thêm rõ chữ quanh 3 kHz và thêm hơi trên 8 kHz, mức rõ có chặn tiếng xì ở chữ s, x. Chạy hoàn toàn trên máy bạn, chỉ nghe ở 127.0.0.1.

Cần: Python 3, FFmpeg. Máy thiếu thì lần đầu mở tool, `setup-env.sh` (Mac/Linux) hoặc `setup-env.bat` (Windows) hỏi rồi cài giúp bằng Homebrew / apt / winget.

- macOS: bấm đúp `chuan-hoa-giong.command` (lần đầu: chuột phải, chọn Mở).
- Windows: bấm đúp `start.bat`. Linux: `bash start.sh`. Trang mở ở http://localhost:8769.
- Đổi cổng: biến `PORT`. Kết quả ở `output/` (tự xoá sau 7 ngày, đổi bằng `KEEP_DAYS`), bản gốc tải lên ở `input/` (xoá sau 1 ngày).
