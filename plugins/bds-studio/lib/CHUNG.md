# Quy trình chung cho các tuyến video BĐS

Áp dụng cho mọi skill trong plugin (trừ `vi-tri` gốc có quy trình riêng). Mọi tuyến xuất video **9:16 (1080x1920)**, mỗi **tập khoảng 60 giây**, đăng TikTok / Reels / Shorts.

`LIB="${CLAUDE_SKILL_DIR}/../../lib"`. Luôn chạy python với `-I`. Render: `npx --yes hyperframes@0.9.92 …`.

## Nguyên tắc nội dung (bắt buộc)

- Sale **cung cấp thông tin, không giả định nhu cầu của khách**: không nói "phù hợp gia đình trẻ của anh chị". Khách tự đối chiếu với mục đích và tài chính của mình.
- **Không bịa số.** Mọi số liệu lấy từ `ho-so.json`, bản đồ (OSM / OSRM) hoặc nguồn công khai có link. Thiếu thì hỏi sale hoặc bỏ cảnh, không điền "ước chừng".
- Mỗi giá trị trong hồ sơ ghi nguồn (`so`, `cdt`, `sale`, `bao`, `ban-do`, `minh-hoa`). Video tự hiện chip nguồn và dòng "Nguồn: …".
- Số giả lập để làm mẫu thì gắn `"nguon": "minh-hoa"`: video tự gắn nhãn "SỐ LIỆU MINH HOẠ". Không gán số minh hoạ cho tên một dự án có thật.
- Video là **tư vấn bán hàng**: nói lợi thế bằng số có nguồn, không làm tập hay cảnh liệt kê rủi ro, điểm trừ, hạn chế. Không bịa ưu điểm để bù.
- Mốc tiến độ, chính sách thanh toán kể theo hướng **lợi thế mua sớm**: mua từ lúc mở bán ký hợp đồng mua bán thì được giá đầu, giãn thanh toán theo tiến độ; đợi bàn giao mới mua thì giá thường đã lên. Không nói con số tăng giá cụ thể nếu không có nguồn.
- Hạ tầng phải nói rõ 1 trong 4 trạng thái: đã hoàn thành / đang thi công / đã phê duyệt / mới đề xuất.
- **Quy định truyền thông của chủ đầu tư** (sale bị phạt nếu vi phạm): hỏi sale dự án có quy định không, ghi vào `ho-so.json`:
  `"quy_dinh": {"cam_tu": ["cắt lỗ", "xả hàng", "giảm giá sâu"], "cam_hinh": ["mặt bằng tầng", "mặt bằng căn hộ"], "gia_theo_tai_lieu": true, "nguon": "số thông báo / sale báo"}`.
  `plan` chép sang `scenes.json`, `make` dừng nếu lời thoại / chữ / băng chữ có chữ cấm (cả viết không dấu) hoặc dùng ảnh tên giống mặt bằng (mặt bằng, layout, hộp đèn…), và nhắc đối chiếu mỗi câu nói giá, chiết khấu, ưu đãi với tài liệu chủ đầu tư. Không có `quy_dinh` thì không kiểm. Không đưa mặt bằng tầng / mặt bằng căn vào video khi bị cấm, kể cả vẽ lại; loại căn và diện tích bằng chữ vẫn được.

## Các bước

1. **Hồ sơ**: có `ho-so.json` chưa? Chưa thì dùng skill `ho-so` (hoặc `python3 -I "$LIB/hoso.py" new ho-so.json`). Kiểm: `python3 -I "$LIB/hoso.py" check ho-so.json <tuyen>`; thiếu thì `hoso.py ask ho-so.json <tuyen>` để in câu hỏi cho sale.
2. **Lên tập**: lệnh `plan` của từng skill tạo `<thu-muc>/<tuyen>-<tap>/scenes.json`. Mỗi tập là một video riêng. Sửa tiêu đề trong `scenes.json` cho tự nhiên: 2 dòng, mỗi dòng ngắn (chữ tự co lại cho vừa một hàng). Tiêu đề intro là hook (xem mục **Hook 3 giây đầu**), không đặt dạng câu hỏi.
3. **Lời thoại (bắt buộc, video không có giọng là video chết)**: `plan` tự soạn nháp `"vo"` cho từng cảnh (đánh dấu `"vo_nhap": true`) từ đúng số trên màn hình. Viết lại từng câu như sale đang kể chuyện: câu đầu là hook theo mục **Hook 3 giây đầu**, nói số kèm ý nghĩa ("14 trường ngay trong quãng đi bộ"), câu nối giữa các cảnh, không đọc lại y chữ trên màn hình, không giả định nhu cầu của khách. Xong thì xoá `"vo_nhap"`. Trước khi viết, đọc `~/.zerotts/voice_dict.json`. **`"vo"` là chữ hiện thành phụ đề**: tên riêng, viết tắt, số, đơn vị viết đúng như trên màn hình (OCB, GO!, 8,5%, 52 m², 1/500), không bao giờ viết cách đọc ("Ô Xê Bê", "tám phẩy năm phần trăm", "Gô"). Cách đọc nằm trong dict (`words`, `units`), tts.py tự đổi; tên mới chưa có thì thêm vào dict sau khi nghe lại bằng Whisper. Số viết bằng chữ số; không dùng ~ ·; tiền viết "4 tỷ 80 triệu", không viết "4,08 tỷ".
   `make` tự sinh giọng ZeroTTS (chỉ sinh lại câu đổi chữ), giãn cảnh theo câu đọc, tự thêm **phụ đề** (2 dòng ngắn, chữ sáng dần theo lời, số to hơn). **Không dùng âm thanh hiệu ứng** (vút, tích, ding…): chỉ giọng đọc + nhạc nền. Nhạc tự hạ xuống 0.12. Giọng: `"voice_name"` trong scenes.json (baotrang, maichi, kimoanh, quangminh, giahuy, tiendat…). Đã có model ZeroTTS trên máy thì đặt `PYTTS=<python có zerotts>` và `ZEROTTS_MODEL=<thư mục>`; không thì `setup_tts.sh` tự cài lần đầu.
   Nghe lại 1–2 câu có số lớn (chép bằng Whisper nếu có) trước khi render bản giao. Tắt phụ đề: `"captions": false`.
4. **Dựng**: lệnh `make` của skill → `index.html`. Nếu báo tập > 75s thì chuyển bớt cảnh sang tập khác.
5. **Kiểm**: `npx --yes hyperframes@0.9.92 lint <tap>` (0 lỗi), `snapshot <tap> --at <giữa mỗi cảnh>` và xem contact sheet: chữ không tràn, không đè nhau, số đúng hồ sơ.
6. **Render (một lần, ra thẳng bản giao)**: `npx --yes hyperframes@0.9.92 render <tap> --crf 23 --max-bitrate 6M --buffer-size 12M -o <tap>/renders/<tên>_fhd.mp4`.
   Không render bản gốc rồi nén lại: tốn gấp đôi dung lượng lúc chạy, máy người dùng có thể thiếu chỗ hoặc không có quyền xoá. Âm lượng đã chuẩn từ lúc sinh giọng (`make` đưa giọng về -18 LUFS, bản render ra khoảng -14 LUFS), không cần loudnorm sau. Báo người dùng đường dẫn file, không tự mở.

## Không hứa mốc chưa có

Không nói hay vẽ "sau bàn giao là ra sổ" khi tài liệu không có ngày cụ thể: người xem hiểu thành nhận nhà là có sổ ngay, thực tế ra sổ có khi kéo dài vài năm sau bàn giao. Chỉ nêu mốc ra sổ khi chủ đầu tư công bố thời điểm.

## Hook 3 giây đầu

Người xem quyết định lướt hay ở lại trong 3 giây đầu, nên câu mở đầu (lời đọc và tiêu đề intro) phải nói ngay **cái quan trọng nhất của tập**: con số hoặc lợi thế mạnh nhất, cụ thể, có nguồn.

- **Không mở bằng câu hỏi** hay câu dẫn chung chung. Bỏ hẳn kiểu: "Sống ở đây thế nào, cùng em điểm qua…", "Pháp lý tới đâu rồi?", "Quanh nhà có gì?", "Em nói nhanh về … cho anh chị nắm", "Hôm nay em giới thiệu…".
- **Nói thẳng điểm chính**, tên dự án đi kèm:
  - "Bcons Aria, ra ga metro số 1 chỉ hơn 2 cây số."
  - "Trong một cây số quanh Bcons Aria đã có 5 trường học."
  - "Bcons Aria đã có quy hoạch 1/500 và được miễn giấy phép xây dựng."
- Tiêu đề intro trên màn hình là cùng điểm đó, rút gọn thành 2 dòng: "METRO SỐ 1 / CÁCH 2,5 KM", không phải "QUANH ĐÂY / ĐƯỜNG SÁ RA SAO?".
- Cảnh intro chỉ là cảnh hook: không chào hỏi, không giới thiệu "video này nói về…". Phần giải thích để các cảnh sau.
- Tiêu đề intro mặc định do `plan` tạo ra còn dạng câu hỏi, chỉ là chỗ giữ chỗ: luôn thay bằng hook của tập. `make` cảnh báo nếu lời intro còn câu hỏi hoặc câu dẫn cứng.

## Cắm pin theo lời (cách dựng chính cho tuyến bản đồ)

Không dựng cả tập quanh một nền bản đồ với vòng tròn. Mỗi cảnh là một nhóm (mua sắm, di chuyển, trường, y tế, công viên, ăn uống…) dạng `"type": "pins"`:

- Lời thoại **ngắn**, có câu chuyển ("Sát bên là…", "Đi thêm chút có…", "Xa hơn là…"). Tên địa điểm đặt trong ngoặc vuông: `"vo": "Sát bên là [Vincom Megamall Thảo Điền], chưa tới 200 mét."`. Ngoặc không được đọc, chỉ để canh lúc cắm pin. Chữ trong ngoặc có thể là cụm bất kỳ (ví dụ `[gần nhất]`) nếu tên tiếng Anh khó đọc.
- `"pins": [{"name", "ll": [lat, lon], "dist": "170 M", "img"?, "credit"?}]` theo đúng thứ tự các ngoặc. Pin rơi đúng lúc giọng đọc tới tên (canh bằng Whisper nếu máy có, không thì theo độ dài chữ), camera đẩy nhẹ về phía điểm, nét đứt nối từ nhà.
- Có ảnh thì hiện thẻ ảnh lớn phía dưới, không có thì hiện thẻ tên. Nhóm đông chỉ nêu số trong `"note"` ("· 55 trường trong 3 km") và cắm 2–4 điểm tiêu biểu.
- Tìm điểm có tên: `python3 -I "$LIB/osm.py" diem <lat> <lon>` (ưu tiên nơi nổi tiếng). Tìm ảnh: `python3 -I "$LIB/anh.py" tim "<tên>" <lat> <lon> [--wikidata Q…]`, tải: `anh.py tai "<File:…>" <tap>/assets/places/<ten>.jpg` (in credit, ghi vào `"credit"`). **Xem ảnh trước khi dùng**: Commons hay có ảnh trùng tên khác chỗ. Không có ảnh mở (ví dụ trung tâm thương mại) thì xin ảnh sale chụp, không lấy ảnh Google.
- Không dùng âm thanh hiệu ứng.

## Giao diện theo tuyến

- `song`, `ha-tang`, `vi-tri`: bản đồ (đây là nội dung bản đồ thật).
- `hien-trang`, `so-sanh`: ảnh vệ tinh / ảnh thật làm nền.
- `phap-ly`, `tai-chinh`: **nền sáng, không ảnh vệ tinh** (`"theme": "giay"`). Tiêu đề lớn 2 màu, nhãn cam, ảnh phối cảnh dự án là một dải: to ở mở/kết, thu nhỏ thành dải mảnh ở cảnh nội dung; băng chữ chạy phía dưới (`"ticker"`, tự lấy từ hồ sơ). Ảnh phối cảnh: `"phoi_canh"` trong hồ sơ (ảnh ngang CĐT / sale gửi; đường dẫn tương đối theo thư mục tập hoặc tuyệt đối). Chưa có thì dùng hình khối minh hoạ (căn hộ = toà tháp, đất / nhà phố = nhà thấp), đổi theo tên dự án.

## Câu kết (CTA)

Sale xưng "em", gọi khách "anh chị". Lời đọc cảnh outro kết bằng: "Anh chị quan tâm hay cần tư vấn thêm hãy để lại bình luận, em sẽ gửi thêm thông tin chi tiết." Nút trên màn hình: `ĐỂ LẠI BÌNH LUẬN ĐỂ ĐƯỢC TƯ VẤN`. Không dùng "bình luận chữ giá".

## Nhạc

`"music": {"source": "inspiration"}` (hoặc `city-sunshine`, `happy-whistling-ukulele`: FreePD CC0 kèm gói), hoặc đường dẫn file người dùng đưa. Bỏ hẳn: xoá khoá `music`.

## Các tuyến và tập

| Skill | Tập | Nguồn dữ liệu |
|---|---|---|
| `tron-bo` | không có tập riêng: chạy mọi tuyến đủ dữ liệu rồi gom thư mục giao (`lib/giao.py`) | hồ sơ |
| `tong-quan` | `du-an` (giới thiệu dự án trong 1 phút, xếp đầu bộ) · `chu-dau-tu` (tập đoàn, dự án đã có sổ, pháp nhân dự án) | hồ sơ (tài liệu CĐT) |
| `vi-tri` | vị trí và kết nối; quy mô dự án | OSM, OSRM, Commons |
| `hien-trang` | `tong-quan` (ảnh thật, mặt bằng lô, diện tích) · `chi-tiet` (hiện trạng, đường, điện nước, ngập) · căn hộ dự án đang bán: `quy-mo` (số căn, tầng, loại căn, tiện ích nội khu) | hồ sơ + ảnh sale chụp |
| `phap-ly` | căn hộ dự án: `lo-trinh` (chưa bàn giao) hoặc `so-hong` (đã ở) · nhà đất: `giay-to` · `sang-ten` | hồ sơ (dự án: tài liệu CĐT; nhà đất: sổ) |
| `tai-chinh` | `gia` · `vay` · `thanh-toan` (căn hộ dự án: theo các phương thức thanh toán của chủ đầu tư, `gia.pttt`) | hồ sơ, tự tính trả góp |
| `so-sanh` | `gia-khu-vuc` · `dau-tu` (căn hộ dự án chưa có giá: theo chính sách thuê lại của chủ đầu tư) | hồ sơ (căn so sánh có nguồn) |
| `song` | `tien-ich` (đếm theo 1 / 3 km) · `xanh` (công viên, sân chơi + ghi nhận của sale) | OSM |
| `ha-tang` | `tong-quan` (≤ 5 công trình/tập, nhiều hơn thì `phan-2`…) | nguồn báo / nhà nước + hình tuyến OSM |
