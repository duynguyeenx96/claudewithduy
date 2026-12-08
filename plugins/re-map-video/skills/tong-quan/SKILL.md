---
name: tong-quan
description: Làm video mở màn của bộ BĐS - "Giới thiệu dự án" (dự án trong 1 phút - chủ đầu tư, vị trí, quy mô, loại căn, kết nối, pháp lý, bàn giao, chính sách bán hàng) và "Chủ đầu tư" (tập đoàn là ai, số dự án, sản phẩm đã giao, dự án đã có sổ, pháp nhân dự án). Video 9:16 dạng thẻ, ~45s, số liệu từ hồ sơ (ho-so.json) kèm nguồn. Trigger: /re-map-video:tong-quan [đường dẫn ho-so.json] [tập]
---

# tong-quan — Giới thiệu dự án và chủ đầu tư

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Đọc `$LIB/CHUNG.md` trước. Chưa có `ho-so.json` thì làm theo skill `ho-so` trước.

Làm tập này **sau** các tuyến khác: nó tóm lại số đã có nguồn ở các tập vị trí, quy mô, pháp lý, tài chính. Trong bộ giao, xếp 2 tập này lên đầu (01 giới thiệu, 02 chủ đầu tư).

1. `python3 -I "$LIB/hoso.py" check ho-so.json tong-quan`.
2. `python3 -I "$LIB/cards.py" plan ho-so.json tong-quan <thu-muc> [--tap du-an|chu-dau-tu]`.
   - `du-an`: dùng `du_an.chu_dau_tu`, `vi_tri.dia_chi`, `du_an.quy_mo`, `du_an.loai_can`, `vi_tri.ket_noi` (list `{ten, km}` đo trên bản đồ, cùng số với tập vị trí), `du_an.qh_1500`, `du_an.gpxd`, `du_an.ban_giao`, `gia.pttt`, `khai_thac.cho_thue`.
   - `chu-dau-tu`: cần `du_an.tap_doan` = `{ten, so_du_an, san_pham, co_so_n, co_so[], slogan, phap_nhan, hop_tac, von_vnd, ten_phap_ly}`, lấy từ bộ giới thiệu của chủ đầu tư và văn bản chấp thuận chủ trương. Không có tài liệu CĐT nói về tập đoàn thì không làm tập này, không lấy số từ báo.
3. Viết lời thoại theo CHUNG.md: câu đầu nói số mạnh nhất, tên dự án đã có sổ viết đúng như hiện trên chữ.
4. `python3 -I "$LIB/cards.py" make <thu-muc>/tong-quan-<tap>` → lint → snapshot → render `_fhd.mp4`.
