---
name: tai-chinh
description: Làm video Tài chính BĐS: giá tổng, giá/m², thuế phí, tổng chi phí, vốn tự có, khoản vay, tiền trả hằng tháng (tự tính dư nợ giảm dần, có giai đoạn ưu đãi / thả nổi), tiến độ thanh toán. Video 9:16 dạng thẻ thông tin trên nền ảnh vệ tinh của BĐS, mỗi tập ~60s, số liệu lấy từ hồ sơ BĐS (ho-so.json) kèm nguồn, không bịa số. Trigger: /re-map-video:tai-chinh [đường dẫn ho-so.json] [tập]
---

# tai-chinh — Giá và chi phí sở hữu

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Đọc `$LIB/CHUNG.md` trước (nguyên tắc, lời thoại, render). Chưa có `ho-so.json` thì làm theo skill `ho-so` trước.

1. `python3 -I "$LIB/hoso.py" check ho-so.json tai-chinh` → thiếu bắt buộc thì hỏi sale (`hoso.py ask ho-so.json tai-chinh`).
2. Các tập: `python3 -I "$LIB/cards.py" taps tai-chinh`. Lên tập: `python3 -I "$LIB/cards.py" plan ho-so.json tai-chinh <thu-muc> [--tap <id>]` (mặc định tất cả tập đủ dữ liệu).
3. Sửa `scenes.json` nếu cần (tiêu đề, câu sub). Viết `vo_lines.json` + sinh giọng theo CHUNG.md.
4. `python3 -I "$LIB/cards.py" make <thu-muc>/tai-chinh-<tap>` → lint → snapshot → render một lần ra thẳng `_fhd.mp4` (CHUNG.md bước 6).

Ghi chú: trả góp tính theo dư nợ giảm dần (gốc đều + lãi trên dư nợ). Lãi thả nổi `gia.vay.tha_noi_pct` là giả định do sale đưa, video ghi rõ. Không tự thêm thuế phí sale không đưa.

**Căn hộ dự án chưa có giá từng căn** (`loai` = `can-ho`, không có `gia.tong_vnd`): ghi đủ các phương thức thanh toán của chủ đầu tư vào `gia.pttt` (mỗi phương thức: `ma`, `ten`, `tom_tat` một dòng, `chiet_khau_pct`, `vay_pct`, `ngan_hang`, `ho_tro`, `dot` = danh sách `{dot, pct, vay?}` cộng đủ 100%). Khi đó:
- `thanh-toan`: chiết khấu cao nhất, so các phương thức, lịch đóng của bản chuẩn (phương thức không chiết khấu).
- `vay`: % ngân hàng giải ngân, chính sách hỗ trợ lãi của từng phương thức có vay, vốn đóng trước đợt giải ngân đầu.
Màn hình ghi "Phương thức 1…", không ghi PTTT, HĐMB. Lãi suất sau thời gian hỗ trợ và số năm vay để sale tư vấn riêng: video không tính tiền trả hằng tháng.
