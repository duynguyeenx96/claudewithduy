# QUAY-10: Chữ xanh trên nền sáng (`paper-word`, gói FX Pack 1-02)

Mẫu: reel Facebook "Claude + Skill Kobe Pro Motion" (93s, https://www.facebook.com/share/v/1APujAMpyf/). Chỉ lấy ý 15 giây đầu, không chép màu, font, khung của họ.
Người nói ngồi, phòng chuyển thành nền giấy sáng, từng từ khoá xanh ngọc nổi khối hiện ra từ hạt bụi **sau đầu**, đúng lúc nói, rồi tan thành hạt khi sang từ kế.

**Một clip, xuất 2 bản:** A. Reel 9:16 đã dựng. B. Bản 16:9 cho trang `fx-pack-1-02` (chỉ dùng ở trang này).

Bản thử trên clip TH2: `work/fx-paper-word/TH2_paper-word.mp4`. Xem trước khi quay để biết chữ nằm ở đâu.

---

## 1. Hiệu ứng dùng trong clip

| Hiệu ứng | Nằm ở đâu trên hình | Cần gì khi quay |
|---|---|---|
| `paper-word` | Chữ to **ngang trán, sau đầu**, chữ nhỏ nghiêng phía trên bên trái. Cả phòng thành nền trắng xám | **Trên đầu chừa 1/3 khung.** Tay không giơ lên ngang đầu lúc đang nói từ khoá |
| `lean-in` | Đẩy nhanh vào mặt, chữ nhỏ trên đầu | Không cần gì |

Phần tách người giờ dùng mô hình mới (RobustVideoMatting): **ghế lưới, laptop đều được**, không cần tường trơn.

---

## 2. Dựng cảnh

### Máy quay
- iPhone **quay dọc**, **4K 30fps**, **tắt Video HDR**, **khoá AE/AF** vào mặt.
- Khung **giống TH2**: ngồi bàn, laptop phía trước, khung từ trên đầu xuống ngang bụng.
- **Hạ máy thấp hơn hoặc lùi ra một chút so với TH2**, để **trên đầu còn khoảng 1/3 khung** (TH2 hơi chật, chữ phải lấn lên dải trên).
- Ngồi **giữa khung**.

### Phòng
- Giữ nguyên phòng đang quay (tường, kệ, ghế lưới đều được: phòng sẽ bị thay bằng nền sáng).
- Ánh sáng mặt đều, không ngược sáng: phòng tối mà mặt sáng thì viền tóc tách đẹp hơn.

### Trang phục, tư thế
- **Áo đen** như TH2 (hoặc xám, trắng ngà). **Không áo xanh ngọc, xanh lá**: chữ xanh sẽ chìm vào áo.
- Hai tay đặt trên bàn hoặc cầm nhẹ trước ngực. Chỉ làm động tác ở chỗ bảng ghi, **không giơ tay qua vai** trong lúc chữ đang hiện (ngón tay vẫy nhanh cạnh đầu dễ bị viền mờ).

---

## 3. Thoại (khoảng 15 giây)

Giọng tự tin, hơi nhanh như mẫu. Nói rõ từ in đậm (chữ đó lên hình). Dấu `·` là ngắt ngắn nửa giây (chữ cần nửa giây để hiện từ hạt).

| # | Thoại | Hiệu ứng (chữ trên hình: nhỏ / TO) | Động tác |
|---|---|---|---|
| 1 | "Toàn bộ **chữ** · và **hiệu ứng** trong video này," | `paper-word`: `toàn bộ` / **CHỮ** → `và` / **HIỆU ỨNG** | Nhìn thẳng ống kính, tay trên bàn |
| 2 | "mình không hề **dựng tay** · một **lần nào**." | `paper-word` (nối tiếp): `mình không hề` / **DỰNG TAY** → `một` / **LẦN NÀO** | Lắc đầu nhẹ ở "không hề" |
| — | (ngừng 1 giây) | | Đứng yên |
| 3 | "Chỉ một câu lệnh, · Claude gắn **đúng từng chữ** mình nói." | `lean-in`: `ĐÚNG TỪNG CHỮ` | Gõ nhẹ ngón tay xuống bàn ở "đúng từng chữ" |
| — | (ngừng 1 giây) | | Đứng yên |
| 4 | "Hiệu ứng này nằm trong **FX Pack**, · **miễn phí**, · link ở dưới." | `paper-word`: `nằm trong` / **FX PACK** → `hoàn toàn` / **MIỄN PHÍ** | Mỉm cười, nhìn ống kính 2 giây sau chữ "dưới" |

**Đọc liền để tập:**
> Toàn bộ chữ và hiệu ứng trong video này, mình không hề dựng tay một lần nào. · Chỉ một câu lệnh, Claude gắn đúng từng chữ mình nói. · Hiệu ứng này nằm trong FX Pack, miễn phí, link ở dưới.

Ghi chú: câu 1–2 là một lần `paper-word` (4 cụm chữ liền nhau), câu 4 là lần thứ hai. Luật gói cho tối đa 2 lần, không liền nhau, nên câu 3 dùng `lean-in` chen giữa.

---

## 4. Cách quay

1. Quay thử 5 giây, xem lại: trên đầu còn 1/3 khung, áo không xanh, mặt đủ sáng.
2. Quay **3 lượt** cả bài. Vấp thì ngừng 1 giây, nói lại **nguyên câu** đó, quay tiếp.
3. Câu 1, 2 và 4: **ngắt nửa giây trước mỗi từ in đậm**. Nói liền quá thì chữ cũ chưa tan hết đã sang chữ mới.
4. Kết bài nhìn ống kính **2 giây** (chữ "MIỄN PHÍ" cần thời gian tan và nền trở lại phòng).
5. Không lọc màu trên điện thoại.

## 5. Gửi tao

- File .MOV gốc → `quay-site/paper-word.mov` (nhiều lượt thì `paper-word-1.mov`, `-2`, `-3`).
- Nhắn: **"xong paper-word"**.

## 6. Tao làm gì với nó

1. Kiểm tra HDR, chọn lượt, cắt lặng, chuẩn hoá giọng -14 LUFS.
2. Whisper lấy mốc từng từ, viết plan `paper-word` (các mốc `at` đúng lúc nói từ in đậm) + `lean-in`, chạy bằng plugin `fx-pack-1-02`. Đây cũng là lần chạy thật để kiểm gói và bộ tách nền mới.
3. SFX nhỏ từ bộ `sfx/`: tiếng hạt lấp lánh nhẹ lúc chữ hiện, whoosh ngắn lúc nền chuyển sáng. Nhạc nền bạn chọn, có đoạn vào đoạn ra, không phủ kín.
4. Xuất:
   - `PAPER-WORD-DA-DUNG.mp4`: 9:16, bản đã dựng (A).
   - `fx-pack-1-02-paper-word.mp4`: 16:9 cho trang `fx-pack-1-02` (B), không dùng lại ở chỗ khác.
5. Gắn video B lên trang `fx-pack-1-02`, rồi commit cùng hiệu ứng và bộ tách nền mới.
