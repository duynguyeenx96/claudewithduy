# QUAY-05: Dựng Reels talking head (kiểu "Reels Video Editing")

Mẫu: reel của Zentic Media (Facebook, 23s), lưu tại `quay-site/reels-edit-mau.mp4`.
Đây không phải loại đọc tên hiệu ứng. Người nói chuyện bình thường, còn hiệu ứng **bám theo nội dung câu nói**: từ khoá phát sáng, chữ chui sau đầu, thẻ cảnh báo khi nói về vấn đề, thẻ icon khi liệt kê bước.

**Một clip quay, xuất 2 loại:**
- **A. Trước / Sau**: khung giới thiệu, 2 điện thoại nghiêng. Bên trái nhỏ là clip gốc (TRƯỚC), bên phải lớn là bản đã dựng (SAU), tiêu đề to phía trên. Dùng để khoe dịch vụ dựng.
- **B. Chỉ bản Sau**: 9:16 full màn, đăng như một video talking head bình thường.

---

## 1. Bộ hiệu ứng (8 loại có trong mẫu)

| # | Tên | Trông như thế nào | Bật khi câu nói có |
|---|---|---|---|
| H1 | **Chữ phát sáng** | Phụ đề kiểu mới: chữ nhỏ trắng, từ khoá to màu gradient phát sáng, 1–2 chữ nghiêng có chân xen vào. Đặt ở nửa dưới khung | Từ khoá chính của câu |
| H2 | **Chữ sau đầu** | Từ khoá to đặt phía trên, nửa dưới chữ chui ra sau đầu người (tách nền) | Câu mở chủ đề |
| H3 | **Vòng sáng đen trắng** | Khung lùi ra, hình chuyển đen trắng, vòng tròn sáng quanh đầu kèm tia lấp lánh, chữ chạy trên đầu, một thẻ nhỏ chú thích cảm xúc | Câu nói về cảm xúc: sợ, run, áp lực |
| H4 | **Khung REC** | 4 góc khung ngắm máy quay và chấm đỏ REC nhấp nháy | Câu nói về việc quay, bấm máy |
| H5 | **Thẻ cảnh báo đỏ** | Thẻ đỏ bóng có icon ⚠, lần lượt trượt vào chồng lên nhau | Câu nêu vấn đề, câu hỏi khó |
| H6 | **Lóe sáng xanh** | Luồng sáng xanh quét ngang khung để chuyển đoạn | Chuyển từ vấn đề sang giải pháp |
| H7 | **Thẻ icon 3D** | Hàng thẻ kính bóng, mỗi thẻ 1 icon 3D kèm chữ viết tay bên dưới, bật lên theo từng từ | Câu liệt kê bước: 1, 2, 3, 4 |
| H8 | **Bong bóng chat** | Ảnh đại diện tròn + bong bóng chat đang gõ chữ | Câu kết, lời nhắn, kêu gọi |

Nền của mọi đoạn: chỉnh màu điện ảnh (tối, tương phản), phóng to nhẹ ở đầu câu và cắt khoảng lặng.
Màu và chữ tao làm theo nhận diện của site (kem, đen, cam), **không chép màu tím và chữ của mẫu**.

### Biến thể 2: style XANH CHANH (cùng clip, không quay thêm)

Mẫu 2: reel của Ahmad Ali (Facebook, 23s), lưu tại `quay-site/mau-5.mp4`. **Cùng clip gốc với mẫu 1**, editor khác dựng.
Cùng 8 hiệu ứng trên, khác ở cách làm:

- **Chữ:** 1 font sans đậm, từ khoá to **màu xanh chanh** (#D4FF3A) phát sáng nhẹ. Chữ phụ trắng, nhỏ, nằm trên và dưới từ khoá ("If the / **Prospects** / meet you"). Không xen chữ nghiêng có chân.
- **Màu nền:** tối, giảm bão hoà, tương phản cao. Không đen trắng hẳn, chỉ ngả lạnh.
- **H2 Chữ sau đầu:** từ khoá xanh chanh to cỡ gần hết bề ngang khung ("con**tent**" bị đầu che một phần).
- **H3 Vòng sáng:** vòng mảnh màu kem, thẻ nhỏ màu cam đất cạnh đầu. Không chuyển đen trắng.
- **H5 Thẻ đỏ:** thẻ đỏ sẫm trong mờ, icon ⚠ và ✕, chữ trắng nhỏ.
- **H7 Thẻ icon:** thẻ đỏ sẫm trong mờ, icon 3D, nhãn IN HOA nhỏ (LÊN Ý, QUAY, KỊCH BẢN, DỰNG, ĐĂNG).
- **H8:** thanh ngang gradient xanh rêu, chữ nghiêng "giá trị…" và ảnh đại diện nhỏ bên trái.
- **Kết:** "cùng nhau" xanh chanh to, câu chốt.

Từ cùng 1 clip quay, tao xuất **cả 2 style** (cam site và xanh chanh). Hai bản đặt cạnh nhau khoe được rằng 1 lệnh đổi được cả style.

---

## 2. Dựng cảnh

### Máy quay
- iPhone **quay dọc**, ống **1x**, **4K 30fps**, **tắt Video HDR**.
- Chân máy ngang mắt, chạm giữ mặt trên màn hình để **khoá AE/AF**. Không chạm máy trong lúc quay.
- Máy cách người khoảng **1 m**.

### Khung hình
```
┌──────────────────────┐
│   (trống ~1/4 khung)  │  ← chỗ cho chữ sau đầu (H2), chữ trên đầu (H3)
│      ▲ đỉnh đầu ~28%  │
│     (   mặt   )       │  mặt ở GIỮA ngang, ~38% chiều cao
│    /   vai     \      │
│   |   ngực      |     │  ← vùng phụ đề phát sáng (H1), thẻ đỏ (H5),
│   |   tay       |     │    thẻ icon (H7) nằm đây, đè lên ngực/bụng
└──────────────────────┘  ← mép dưới ngang bụng
```
- **Ngồi giữa khung.** Lấy từ trên đầu xuống ngang bụng (rộng hơn selfie một chút) để chừa chỗ cho chữ và thẻ.
- Tay khoa tự nhiên trước ngực được, nhưng **không đưa tay che mặt**.

### Phòng
- Phòng **tối**, nền có chiều sâu: ghế, cây, kệ phía sau, cách tường **ít nhất 1,5 m**.
- Đèn chính chiếu mặt, lệch 45°. Nền tối hơn mặt rõ rệt, giống mẫu.
- Áo tối hoặc trơn, mũ đội hay không đều được.
- **Mic để trong khung** (cầm tay hoặc mic để bàn) cho có chất podcast. Hiệu ứng H3 lùi khung sẽ lộ ra mic.

---

## 3. Thoại (khoảng 25–30 giây)

Nói **như đang nói chuyện với 1 người**, không đọc. Nhấn mạnh **từ in đậm**: đây là từ khoá tao làm to và phát sáng.
Mỗi dòng là 1 nhịp. Giữa các dòng nghỉ thoải mái, tao cắt hết khoảng lặng.

| Nhịp | Thoại | Hiệu ứng | Biểu cảm, động tác |
|---|---|---|---|
| 1 | "Khách hàng muốn **gặp** bạn trước khi họ chịu mua." | H1 Chữ phát sáng | Nhìn thẳng, giọng chắc, 1 tay mở ra |
| 2 | "Bạn biết làm **nội dung** là cần." | H2 Chữ sau đầu | Gật nhẹ, ngồi yên đầu |
| 3 | "Nhưng cứ bật **camera** lên là **run**." | H3 Vòng sáng đen trắng | **Mặt căng thẳng**, tay đặt lên cổ hoặc ngực, nhăn mặt nhẹ |
| 4 | "Mà kể cả khi đã **bấm quay** rồi…" | H4 Khung REC | Tay làm động tác bấm nút |
| 5 | "…thì lại không biết **nói gì**. Cũng không biết video đó **ra đơn** kiểu gì." | H5 Thẻ cảnh báo đỏ (2 thẻ: "Nói gì bây giờ?", "Làm sao ra đơn?") | Nhún vai, hai tay ngửa lên bối rối |
| 6 | "Nên mình làm cái này." | H6 Lóe sáng xanh | Đổi giọng sáng hơn, cười, hơi nhoài tới |
| 7 | "**Lên ý.** **Quay.** **Dựng.** **Đăng.**" | H7 Thẻ icon 3D (não, máy quay, bút, điện thoại) | **Đếm ngón tay** 1, 2, 3, 4. Nói chậm, cách nhau rõ |
| 8 | "Bạn chỉ cần ngồi nói. Phần còn lại, Claude lo." | H1 Chữ phát sáng | Thả lỏng, ngả ra sau nhẹ |
| 9 | "Comment **QUAY**, mình gửi bạn." (*) | H8 Bong bóng chat | Chỉ tay xuống dưới, cười |

(*) Câu kêu gọi phải là thứ mày gửi được thật, ví dụ link trang claudewithduy.io.vn. Muốn đổi chữ khoá thì sửa trước khi quay.

**Đọc liền để tập:**
> Khách hàng muốn biết giá trị mà bạn, sản phẩm của bạn quảng cáo mang lại lợi ích gì trước khi họ chịu mua. Bạn biết là phải làm video. Nhưng cứ bật camera lên là run. Mà kể cả khi đã bấm quay rồi, thì lại không biết nói gì. Cũng không biết video đó ra đơn kiểu gì. Nên mình làm cái này. Lên ý tưởng. Quay. Dựng. và Đăng bài. Bạn chỉ cần ngồi nói. Phần còn lại, Claude lo. Comment QUAY, mình gửi bạn.

---

## 4. Cách quay

1. Quay **2–3 lượt liền** cả bài. Vấp câu nào thì dừng 1 giây, **nói lại nguyên câu đó** rồi đi tiếp. Tao cắt chỗ hỏng.
2. Nhịp 3 (run) và nhịp 7 (đếm ngón tay) là 2 chỗ hiệu ứng mạnh nhất: diễn rõ tay, rõ mặt.
3. Trước lượt đầu: quay thử 5 giây, xem lại để chắc khoá AE/AF, mặt ở giữa, có chừa trên đầu.
4. **Clip gốc là bản TRƯỚC** trong video Trước/Sau. Đừng tự chỉnh màu hay lọc trên điện thoại.

## 5. Gửi tao

- File .MOV gốc từ iPhone → `quay-site/`, đặt tên ví dụ `reels-edit.mov`.

## 6. Tao làm gì với nó

1. Kiểm tra HDR, chọn lượt tốt nhất, cắt khoảng lặng và chỗ vấp. Giọng chuẩn hoá về -14 LUFS.
2. Whisper lấy mốc từng chữ, tách người khỏi nền cho H2 và H3.
3. Dựng 8 hiệu ứng theo bảng trên, khớp từng từ khoá. Thêm chỉnh màu, phóng to đầu câu, SFX (whoosh, pop, cảnh báo, tiếng bấm máy), nhạc nền FreePD.
4. Xuất:
   - `REELS-SAU.mp4` và `REELS-SAU-XANH.mp4`: 9:16, chỉ bản đã dựng, mỗi style 1 file (loại B).
   - `REELS-TRUOC-SAU.mp4`: 9:16, khung 2 điện thoại TRƯỚC/SAU chạy song song, tiêu đề "DỰNG REELS", chân trang ghi claudewithduy.io.vn (loại A).
   - Bản 16:9 cho site: **1 video** đặt 2 khung TRƯỚC/SAU cạnh nhau trên nền site, không tách thành 2 video riêng.
5. Lên site, kiểm tra bản live.
