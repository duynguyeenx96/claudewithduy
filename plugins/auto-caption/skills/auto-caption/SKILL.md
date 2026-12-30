---
name: auto-caption
description: Tự làm phụ đề cho video người nói (dọc 9:16 hoặc ngang) - nghe lời bằng Whisper hoặc đọc file .srt có sẵn, chia thành từng màn vài chữ, chữ đang nói sáng lên / đổi màu, từ khoá (con số, tên riêng) to hơn, rồi ghép lên video. Đổi được kiểu chữ theo ý: màu chữ, màu chữ đang nói, viền, ô màu nền sau chữ, hộp nền cả dòng, nảy hay không nảy, cỡ chữ, số chữ mỗi màn, vị trí; có 12 mẫu chữ phối 2 font (chữ chính + chữ viết tay, màu ánh kim) chọn bằng số trên ảnh thử; lưu kiểu riêng để dùng lại. Dùng khi người dùng muốn "phụ đề", "caption", "auto caption", "phụ đề động", "phụ đề karaoke", "phụ đề nhảy chữ", "chữ viết tay", "phụ đề sang", "chọn mẫu chữ", đưa file .srt muốn ra video có phụ đề, hoặc gõ /auto-caption <video>.
---

# /auto-caption: phụ đề tự động

`S=${CLAUDE_SKILL_DIR}/scripts/auto_caption.py`. Đặt đường dẫn file trong dấu nháy kép (người dùng hay kéo file vào terminal, có dấu nháy hoặc `\ `).

## 0. Kiểm tra máy (lần đầu dùng, hoặc khi có lỗi)

```bash
python3 $S doctor          # --fix để tự cài gói Python còn thiếu
```

Có dòng `[thiếu]` thì báo đúng lệnh "cách sửa" cho người dùng và dừng. `[tuỳ]` không chặn gì: trình nghe lời chỉ cần khi đưa video mà không có .srt, lần đầu nghe sẽ tự cài (~1 phút).

## 1. Lập kế hoạch (chưa dựng gì)

```bash
python3 $S plan "<video>"                        # máy nghe lời
python3 $S plan "<video>" --srt "<file.srt>"     # lời theo .srt, thời gian từng chữ lấy từ video
python3 $S plan --srt "<file.srt>"               # chỉ có .srt: ra lớp phụ đề trong suốt
```

Thêm `--style <tên>` và `--set khoá=giá_trị …` nếu người dùng đã nói kiểu muốn (xem mục 3). Mặc định `tu-nhien`.

- **Nối với plugin khác:** có sẵn `<video>.words.json` (do Cắt thô, FX Pack hay lần chạy trước tạo) thì dùng luôn, không nghe lại. Video đã qua Cắt thô thì chạy trên `_cat.mp4`.
- Video không có tiếng và không có .srt: script dừng. Báo người dùng gửi file có tiếng, **không** làm tiếp.
- Kết quả: `<tên>.caption.json` + danh sách màn đánh số, `[chữ]` là từ khoá sẽ làm to.

## 2. Duyệt lời và chia màn (bắt buộc)

Đọc danh sách, tự sửa trước rồi đưa người dùng xem một lần:

- Lời máy nghe sai tên riêng, tiếng Anh, tên app, con số: sửa `w` trong `caption.json` theo ngữ cảnh. Chỗ không chắc thì hỏi.
- Màn ngắt giữa cụm nghĩa ("Claude | Code", "200 | nghìn"): dời chữ giữa các màn trong `screens`.
- Từ khoá: mỗi màn tối đa 1 chữ `"k": true`, ưu tiên con số, tên riêng, chữ người nói nhấn. Bỏ `k` ở chữ không đáng làm to.
- Dùng mẫu chữ 2 font (mục 3b): chọn thêm chữ viết tay cho từng màn, `"v": true` ở 1-2 chữ **đầu** hoặc **cuối** màn (chữ ở giữa bị bỏ qua). Chọn theo nghĩa: chữ mang cảm xúc hoặc hành động; không chọn con số, tên riêng, từ đệm (mà, thì, là), không cắt đôi một từ ghép. Màn không có chữ hợp thì để máy tự chọn.
- Không đổi `s` / `e` (thời gian) trừ khi người dùng chỉ ra chỗ lệch.

Trình bày lại dạng `01  0.00-0.94  Mình là [Duy]`, nói ngắn đã sửa gì. Người dùng đồng ý mới dựng.

## 3. Kiểu chữ

```bash
python3 $S styles                                           # kiểu có sẵn, kiểu đã lưu, mọi khoá
python3 $S style "<video>" --style vang-nay                  # đổi kiểu
python3 $S style "<video>" --set active=#FF3B5C bounce=0     # chỉnh từng khoá
python3 $S style "<video>" --set box=word box_color=#00C2FF --save xanh   # lưu kiểu riêng, lần sau --style xanh
```

Kiểu có sẵn: `tu-nhien` (mặc định: chữ trắng, chưa nói thì mờ, tới lúc nói sáng lên, từ khoá to hơn), `vang-nay` (chữ đang nói vàng, nảy, viền đen, 2-4 chữ), `nen-mau` (chữ đang nói nằm trong ô màu, không nảy), `hop-toi` (cả dòng trong hộp đen mờ).

Dịch lời người dùng sang khoá:

| Người dùng nói | Khoá |
|---|---|
| màu chữ / chữ đang nói màu … | `color=` / `active=` (#RRGGBB) |
| không nảy / nảy mạnh hơn | `bounce=0` / `bounce=0.25` |
| viền chữ, viền màu … | `outline_w=0.08 outline=#000000` (bỏ viền: `outline_w=0`) |
| tô nền chữ đang nói | `box=word box_color=… active=…` (chữ trên nền cần tương phản) |
| hộp nền cả dòng | `box=line box_color=#000000 box_alpha=0.6` |
| bỏ nền | `box=none` |
| chữ chưa nói đừng mờ | `dim=1` |
| chữ to / nhỏ hơn | `size=0.08` / `size=0.06` (mặc định 0.068) |
| từ khoá đừng to | `key_scale=1` |
| mỗi lần ít / nhiều chữ hơn | `words=2-4` / `words=4-7` (tự chia màn lại, giữ chữ đã sửa) |
| viết hoa | `upper=true` |
| phụ đề cao / thấp hơn, đang che mặt | `pos=0.62` / `pos=0.78` (mặc định 0.70) |
| chữ đậm hơn | `weight=extrabold` |
| dùng font khác | `font="<đường dẫn .ttf/.otf>"` (script từ chối font thiếu dấu tiếng Việt, báo chữ nào thiếu; về lại mặc định: `font=`) |

Người dùng nói "lưu kiểu này", "lần sau dùng kiểu này" → `--save <tên ngắn>`.

### 3b. Mẫu chữ phối 2 font

Người dùng muốn phụ đề đẹp / sang, chữ viết tay, hoặc muốn xem mẫu để chọn: xuất ảnh thử, đưa đường dẫn ảnh cho họ chọn số. Không tự chọn thay khi họ muốn chọn.

```bash
python3 $S mau "<video>"                      # ảnh <tên>.mau.png: 12 mẫu có số, đặt trên khung hình và câu nói thật
python3 $S mau "<video>" --nhom bds --man 4   # chỉ mẫu của một ngành, thử bằng màn số 4
python3 $S style "<video>" --style 4          # chọn theo số hoặc tên (ven-song)
python3 $S style "<video>" --style tron-bds   # mỗi màn một mẫu, trộn trong cùng ngành
```

Ngành: `noi` (người nói, mặc định khi không rõ), `bds`, `thoi-trang`, `do-an`, `dam-cuoi`, `lam-dep`. Trộn chỉ có ở `noi`, `bds`, `thoi-trang`, `do-an`. Muốn riêng một màn dùng mẫu khác: thêm `"mau": "<tên mẫu>"` vào màn đó trong `caption.json`.

| Người dùng nói | Khoá |
|---|---|
| đổi màu chữ chính / chữ viết tay | `mau_chinh=#RRGGBB` / `mau_tay=#RRGGBB` (tự tạo ánh kim quanh màu đó) |
| màu phẳng, bỏ ánh kim | `anh_kim=0` |
| video bị tối phía dưới / chữ chìm | `nen_toi=0` … `1` (mặc định 0.6) |
| đổi font chính / font viết tay | `font="…"` / `font_tay="…"` |
| to / nhỏ, cao / thấp, số chữ, viết hoa | `size` (mặc định của mẫu 0.115), `pos`, `words`, `upper` như trên |

Các khoá `active`, `dim`, `bounce`, `outline`, `box`, `key_scale` không có tác dụng với mẫu 2 font.

## 4. Dựng

```bash
python3 $S render "<video>"              # ra <tên>_caption.mp4 (giữ độ phân giải, tiếng gốc)
python3 $S render "<video>" --overlay    # ra lớp phụ đề trong suốt <tên>_caption.mov để ghép trong CapCut / Premiere
```

- Không ghi đè: `_caption2`, `_caption3`… File gốc không bị sửa. Không tự mở file kết quả.
- Kèm `<tên>_caption.srt` (đã chia màn) và `<tên>_caption.words.json` (lời đã sửa): **chạy FX Pack trên `_caption.mp4` thì dùng luôn file này, không nghe lại.**

## 5. Kiểm và báo lại

Cắt 2-3 khung ở giữa các màn (`ffmpeg -ss <giây> -i <out> -frames:v 1 x.png`) rồi xem: dấu tiếng Việt đủ, chữ không tràn khung, không đè mặt. Lỗi thì chỉnh `pos` / `size` / `words` rồi dựng lại.

Báo bằng ngôn ngữ người dùng đang viết: đường dẫn file, số màn, kiểu đã dùng, những chữ đã sửa hoặc còn chưa chắc. Gợi ý: muốn đổi kiểu thì nói, dựng lại mất vài giây; muốn thêm hiệu ứng thì chạy FX Pack trên `_caption.mp4`.

## Người dùng muốn sửa plugin

Đổi kiểu, màu, font: dùng khoá ở mục 3, không sửa code. Muốn thêm thứ khoá không có (hiệu ứng chữ mới, kiểu xuất khác): plugin cài từ marketplace nằm trong cache của Claude Code và bị ghi đè khi cập nhật, nên trước khi sửa code, chép cả thư mục plugin (`${CLAUDE_PLUGIN_ROOT}`) ra chỗ người dùng chọn, sửa bản chép, rồi chạy bằng `claude --plugin-dir <thư mục>` hoặc thêm vào kho plugin riêng của họ. Kiểu đã lưu nằm ở `~/.claudewithduy/auto-caption-styles.json`, không mất khi cập nhật.

## Thứ tự khi dùng chung

Cắt thô (`_cat.mp4`) → Auto Caption (`_cat_caption.mp4`) → FX Pack. Cắt sau khi đã có phụ đề thì phụ đề lệch: luôn cắt trước. Mỗi bước dùng lại `.words.json` của bước trước.
