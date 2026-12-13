---
name: cat-tho
description: Cắt thô video người nói (A-roll) trước khi gắn hiệu ứng - bỏ khoảng lặng, rồi tìm chỗ nói vấp, bắt đầu hụt, câu nói lại (quay 2 lần) và tiếng đệm "ừm, ờ" cho người dùng duyệt từng chỗ, xuất 1 lần ra file _cat.mp4 kèm lời thoại đã dời thời gian để FX Pack dùng tiếp. Hiểu tiếng Việt (giữ dấu, không coi câu liệt kê "nào là…, nào là…" hay từ láy là lỗi). Dùng khi người dùng muốn "cắt thô", "cắt khoảng lặng", "bỏ đoạn ngập ngừng", "cắt chỗ nói vấp / nói lại", "làm gọn video quay", "dead air", hoặc gõ /cat-tho <video>.
---

# /cat-tho: cắt thô video người nói

Bước đầu tiên của dựng video người nói: bỏ khoảng lặng và lỗi nói, **trước** FX Pack / fx2. Chỉ cắt, không đổi hình hay tiếng.

`S=${CLAUDE_SKILL_DIR}/scripts/cat_tho.py`. Cần `python3` và `ffmpeg` (thiếu thì báo lệnh cài: macOS `brew install ffmpeg`, Windows `winget install ffmpeg`, rồi dừng). Lần đầu nghe lời thoại sẽ tự cài trình nhận giọng (faster-whisper, ~1 phút).

Người dùng thường kéo file vào terminal (đường dẫn có thể có dấu nháy hoặc `\ `). Đặt đường dẫn trong dấu nháy kép.

## 1. Lập kế hoạch (chưa cắt gì)

```bash
python3 $S plan "<video>"            # --gap 0.4 nếu muốn nhịp nhanh hơn, 0.7 nếu muốn giữ nhiều chỗ thở
```

- Nghe lời thoại (lưu `<video>.words.json` cạnh video, lần sau dùng lại), tính khoảng lặng sẽ bỏ, in **đề xuất lỗi nói** có mã `c1, c2…`.
- Video không có tiếng: script dừng. Báo người dùng gửi file có tiếng, **không** làm tiếp.
- Cảnh báo HDR: báo lại nguyên văn cho người dùng.

## 2. Duyệt đề xuất (bắt buộc, không tự cắt)

Máy chỉ so chữ, không hiểu ý. Đọc **từng** đề xuất cùng `context`, tự quyết trước rồi hỏi người dùng một lần:

- `bắt đầu hụt` / `vấp`: thường đúng. Kiểm phần bị bỏ có phải câu bỏ dở, nói nhầm tên, nói lắp không.
- `nói lại` cách xa (đề xuất `xem`): có thể là quay 2 lần (cắt bản trước) **hoặc** cố ý nhắc lại ý chính ở cuối video (giữ). Hỏi người dùng.
- `tiếng đệm` "à", "ừ": có khi là ý ("à, còn cái này nữa") → giữ.
- Lời nhận sai chữ (tên riêng, tiếng Anh) là bình thường: đọc theo ngữ cảnh, đừng vì chữ sai mà cắt.
- Thấy lỗi máy bỏ sót khi đọc lời (một câu nói 2 lần, một đoạn ngập ngừng): thêm khoảng tay `--cut-range <bắt đầu>-<kết thúc>` (giây trên video gốc, lấy từ `words.json`, bắt đầu ở từ đầu tiên bị bỏ, kết thúc ở từ đầu tiên được giữ).

Trình bày cho người dùng dạng: mã · bỏ câu gì · vì sao · mình đề xuất cắt hay giữ. Không có đề xuất nào cũng là kết quả bình thường (nói gọn), đừng cố tìm lỗi.

## 3. Xuất (1 lần, sau khi người dùng đồng ý)

```bash
python3 $S render "<video>" --cut c1,c3 [--cut-range 41.9-55.3] [--out <file>]
```

- Ra `<tên>_cat.mp4` cạnh video gốc (không ghi đè: `_cat2`, `_cat3`…), tối đa FullHD, H.264 + AAC. Chỗ nối có fade tiếng 12 ms nên không nghe tiếng "tách".
- Kèm `<tên>_cat.words.json` + `.lines.json`: lời thoại đã dời theo bản cắt. **Chạy FX Pack trên `_cat.mp4` thì dùng luôn file này, không chạy `words.py` lại.**
- Video gốc không bị sửa. Không tự mở file kết quả.

## 4. Báo lại

Bằng ngôn ngữ người dùng đang viết: thời lượng trước → sau (bỏ bao nhiêu giây, %), đã cắt những đề xuất nào, đường dẫn file. Gợi ý bước tiếp: gắn hiệu ứng bằng FX Pack trên file `_cat.mp4`.

## Luật cắt

- **Khoảng lặng** (theo cut-silences của Herk Edit Kit): nghỉ dưới `--gap` (0,55s) giữ nguyên; nghỉ dài hơn rút còn một hơi thở (0,24s nếu nghỉ ≥ 2s, 0,20s sau dấu chấm câu, 0,14s chỗ khác); đầu video giữ 0,22s trước chữ đầu, cuối giữ 0,34s sau chữ cuối.
- **Bắt đầu hụt**: một cụm mở bằng 2 từ, trong ≤ 8s lại mở đúng 2 từ đó → bỏ lần đầu. Không tính khi phần trước kết thúc bằng dấu phẩy / dấu hỏi (câu liệt kê, tự hỏi tự đáp).
- **Vấp**: cụm 1-4 từ lặp liền nhau → bỏ lần đầu. Từ láy, lặp nhấn ("từ từ", "rất rất", "không không") không tính.
- **Nói lại**: 2 câu cách nhau ≤ 30s giống nhau ≥ 55% (bỏ từ đệm) → bỏ câu trước.
- **Tiếng đệm**: "ừm, ờ, ơ, à, ừ…" đứng riêng.

## Nguồn

Luật cắt khoảng lặng chuyển từ `cut-silences` của [Herk Edit Kit](https://github.com/nateherkai/herk-edit-kit) (MIT, © 2026 Nate Herk), xem `NOTICE.md`. Phần dò lỗi nói viết lại cho tiếng Việt.
