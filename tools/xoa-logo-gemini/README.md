
- Đã nâng `sharp` lên 0.35.5 (bản 0.34.5 bị `npm audit` báo lỗ hổng mức cao ở libvips). Kết quả xoá trên ảnh thử giống hệt bản cũ từng điểm ảnh; đường video chưa kiểm với video có dấu thật. Vẫn nên chỉ kéo vào ảnh/video của chính bạn.

## Chạy

macOS: bấm đúp `xoa-logo-gemini.command` (lần đầu: chuột phải, chọn Mở). Windows: bấm đúp `start.bat`. Linux: `bash start.sh`.
Cần Python 3 và Node.js. Máy thiếu thì lần đầu mở tool, `setup-env.sh` / `setup-env.bat` hỏi rồi cài giúp bằng Homebrew / apt / winget.
