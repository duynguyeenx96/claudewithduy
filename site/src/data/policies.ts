// Các chính sách bắt buộc khi thông báo nền tảng TMĐT kinh doanh trực tiếp có đặt hàng trực tuyến
// với Bộ Công Thương (online.gov.vn, Luật TMĐT + NĐ 248/2026/NĐ-CP). Mỗi trang 1 link để dán vào tờ khai.
// Nội dung bám đúng cách /mua đang chạy nhưng KHÔNG nêu tên hạ tầng/dịch vụ (Cloudflare, SePay, Resend...) hay định dạng mã đơn.
// Thông tin chủ sở hữu lấy từ site.owner trong lib.ts (mst, địa chỉ, điện thoại đọc từ biến build OWNER_*).
import { site } from '../lib';
import { PRODUCTS } from '../../worker/products.js';

const o = (site as any).owner as { name: string; mst: string; address: string; phone: string; email: string };
const d = (site as any).donate as { bank: string; account: string; name: string };
const zalo = (site as any).zalo.link as string;
const fb = site.social.facebook;
// Chưa điền owner.email thì hiện ô vàng [chưa điền] để thấy khi xem local. owner.phone để trống = không công khai số điện thoại.
const todo = (k: string) => `<mark>[chưa điền ${k}]</mark>`;
const mail = o.email ? `<a href="mailto:${o.email}">${o.email}</a>` : todo('email');
const phoneLi = o.phone ? `<li>Điện thoại: ${o.phone}.</li>` : '';

const priceLis = Object.values(PRODUCTS as Record<string, { name: string; price: number | null }>)
  .filter(p => p.price).map(p => `<li>${p.name}: <b>${p.price!.toLocaleString('vi-VN')}đ</b></li>`).join('\n');

export type Policy = { slug: string; title: string; desc: string; body: string };

export const updated = '22/12/2026';

export const policies: Policy[] = [
  {
    slug: 'bao-mat',
    title: 'Chính sách bảo mật thông tin',
    desc: 'Thông tin nào được thu thập khi mua gói, dùng để làm gì và cách yêu cầu xoá.',
    body: `
<h2>1. Thông tin thu thập</h2>
<p>Khi đặt mua một gói trên claudewithduy.io.vn, bạn điền: họ và tên, email nhận gói, số điện thoại. Khi bạn chuyển khoản, hệ thống ghi lại mã đơn, số tiền, thời gian và nội dung chuyển khoản do ngân hàng gửi về. Khi bạn tải gói, hệ thống ghi số lần tải của link.</p>
<p>Website không yêu cầu tạo tài khoản, không thu thập số thẻ hay thông tin đăng nhập ngân hàng. Việc chuyển tiền diễn ra hoàn toàn trong app ngân hàng của bạn.</p>
<p>Trình duyệt của bạn lưu tạm đơn đang thanh toán để tải lại trang vẫn tiếp tục được. Website không dùng cookie quảng cáo hay công cụ theo dõi.</p>
<h2>2. Mục đích sử dụng</h2>
<ul>
<li>Xác nhận đơn hàng, gửi biên nhận và link tải vào email.</li>
<li>Liên hệ khi giao dịch có vấn đề (chuyển thiếu, sai nội dung, không nhận được email).</li>
<li>Báo qua email khi gói bạn đã mua có bản cập nhật (hiệu ứng mới, bản sửa lỗi, hướng dẫn cập nhật).</li>
<li>Giới thiệu hiệu ứng và gói mới, chỉ khi bạn tick ô đồng ý nhận ở form mua.</li>
<li>Giải quyết khiếu nại và thực hiện nghĩa vụ kế toán, thuế.</li>
</ul>
<p>Mỗi email thông báo đều có link huỷ nhận ở cuối thư; bấm vào là không nhận email thông báo nào nữa (biên nhận khi mua gói mới vẫn gửi). Thông tin không dùng để gửi quảng cáo nếu bạn không đồng ý, và không bán hay chia sẻ cho bên thứ ba, trừ khi cơ quan nhà nước có thẩm quyền yêu cầu theo quy định pháp luật.</p>
<h2>3. Lưu trữ và bảo vệ</h2>
<p>Thông tin được lưu trên hệ thống máy chủ có mã hoá đường truyền và giới hạn quyền truy cập. Chỉ chủ sở hữu website và các dịch vụ kỹ thuật cần thiết để vận hành (gửi email, xác nhận giao dịch ngân hàng) được tiếp cận, và chỉ trong phạm vi phục vụ đơn hàng của bạn.</p>
<h2>4. Thời gian lưu trữ</h2>
<p>Thông tin đơn hàng được lưu trong thời gian cần thiết để hỗ trợ bạn và theo thời hạn lưu trữ chứng từ mà pháp luật về kế toán, thuế yêu cầu. Hết thời hạn đó, dữ liệu được xoá.</p>
<h2>5. Quyền của bạn</h2>
<p>Bạn có quyền xem, sửa hoặc yêu cầu xoá thông tin cá nhân của mình (trừ phần pháp luật buộc phải lưu). Gửi yêu cầu tới ${mail}, mình xử lý trong 7 ngày làm việc.</p>
<h2>6. Đơn vị chịu trách nhiệm</h2>
<p>${[o.name, o.mst && `MST cá nhân: ${o.mst}`, o.address && `Địa chỉ: ${o.address}`, o.phone && `Điện thoại: ${o.phone}`, o.email && `Email: ${mail}`].filter(Boolean).join('<br>')}</p>
<p>Website áp dụng các biện pháp bảo vệ dữ liệu theo quy định về bảo vệ dữ liệu cá nhân. Nếu xảy ra sự cố lộ lọt dữ liệu, mình sẽ thông báo cho người bị ảnh hưởng và cơ quan có thẩm quyền theo quy định.</p>`,
  },
  {
    slug: 'khieu-nai',
    title: 'Tiếp nhận và giải quyết khiếu nại',
    desc: 'Kênh gửi phản ánh, yêu cầu, khiếu nại và thời gian xử lý.',
    body: `
<h2>1. Kênh tiếp nhận</h2>
<ul>
<li>Email: ${mail} (hoặc trả lời thẳng email biên nhận của đơn).</li>
${phoneLi}
<li>Nhóm Zalo: <a href="${zalo}">bấm để vào nhóm</a>.</li>
</ul>
<p>Khi gửi, vui lòng kèm mã đơn (có trong email biên nhận và nội dung chuyển khoản), email đã đặt và mô tả vấn đề. Có ảnh chụp giao dịch thì gửi kèm để xử lý nhanh hơn.</p>
<h2>2. Quy trình xử lý</h2>
<ol>
<li>Tiếp nhận và xác nhận đã nhận yêu cầu trong vòng 24 giờ (ngày làm việc).</li>
<li>Kiểm tra đơn hàng, giao dịch và lịch sử gửi link.</li>
<li>Phản hồi hướng xử lý và hoàn tất trong tối đa 7 ngày làm việc kể từ khi nhận đủ thông tin.</li>
</ol>
<h2>3. Nguyên tắc</h2>
<p>Khiếu nại được giải quyết trên tinh thần thương lượng, tôn trọng quyền lợi người tiêu dùng theo Luật Bảo vệ quyền lợi người tiêu dùng. Nếu hai bên không thống nhất được, bạn có quyền gửi yêu cầu tới cơ quan quản lý nhà nước có thẩm quyền hoặc khởi kiện ra toà án theo quy định pháp luật.</p>
<p>Thông tin bạn cung cấp khi khiếu nại được bảo mật theo <a href="../bao-mat/">Chính sách bảo mật</a>.</p>`,
  },
  {
    slug: 'gia',
    title: 'Chính sách giá',
    desc: 'Giá niêm yết, thuế phí và chi phí phát sinh.',
    body: `
<h2>1. Giá niêm yết</h2>
<p>Giá mỗi gói được niêm yết bằng đồng Việt Nam (VNĐ) trên trang gói và trang thanh toán. Số tiền bạn chuyển đúng bằng số hiện trên mã QR.</p>
<ul>
${priceLis}
</ul>
<p>Các giá trên đã bao gồm thuế và phí. Gói chưa có trong danh sách là gói chưa có giá.</p>
<h2>2. Thuế và phí</h2>
<p>Giá niêm yết là giá cuối cùng, đã bao gồm các khoản thuế theo quy định. Website không thu thêm phí giao hàng, phí xử lý hay phí nào khác. Sản phẩm là gói số giao qua email nên không có phí vận chuyển.</p>
<p>Phí chuyển khoản (nếu có) do ngân hàng của bạn quy định. Hầu hết ngân hàng miễn phí chuyển khoản nhanh 24/7.</p>
<h2>3. Thay đổi giá</h2>
<p>Giá có thể thay đổi theo thời gian hoặc chương trình ưu đãi. Đơn đã tạo áp dụng đúng giá hiện trên mã QR lúc tạo đơn; thay đổi giá sau đó không ảnh hưởng đơn đã thanh toán.</p>`,
  },
  {
    slug: 'thanh-toan',
    title: 'Chính sách thanh toán',
    desc: 'Phương thức thanh toán, cách xác nhận và xử lý chuyển thiếu, chuyển nhầm.',
    body: `
<h2>1. Phương thức</h2>
<p>Thanh toán bằng chuyển khoản ngân hàng qua mã VietQR, không thu tiền mặt, không nhận thẻ trên website.</p>
<ul>
<li>Ngân hàng: ${d.bank}</li>
<li>Số tài khoản: ${d.account}</li>
<li>Chủ tài khoản: ${d.name}</li>
</ul>
<p>Chỉ chuyển vào đúng tài khoản trên. Website không bao giờ yêu cầu chuyển vào tài khoản khác hay cung cấp mã OTP.</p>
<h2>2. Các bước</h2>
<ol>
<li>Chọn gói, điền họ tên, email nhận gói, số điện thoại và đồng ý điều kiện mua.</li>
<li>Hệ thống tạo đơn với mã riêng và mã QR có sẵn số tiền, nội dung.</li>
<li>Quét mã bằng app ngân hàng, hoặc chuyển tay với đúng số tiền và nội dung là mã đơn.</li>
<li>Hệ thống tự xác nhận khi tiền vào (thường dưới 1 phút) và gửi biên nhận kèm link tải vào email.</li>
</ol>
<h2>3. Trường hợp phát sinh</h2>
<ul>
<li><b>Ghi sai hoặc thiếu nội dung:</b> tiền vẫn được ghi nhận nhưng hệ thống không tự khớp đơn. Liên hệ ${mail} kèm ảnh giao dịch, mình kiểm tra tay và gửi gói.</li>
<li><b>Chuyển thiếu:</b> đơn chưa được xác nhận. Bạn chọn chuyển bù phần còn thiếu hoặc nhận lại số đã chuyển.</li>
<li><b>Chuyển dư hoặc chuyển hai lần:</b> phần dư được hoàn lại vào tài khoản đã chuyển trong 7 ngày làm việc.</li>
</ul>`,
  },
  {
    slug: 'dieu-kien',
    title: 'Điều kiện và hạn chế khi mua',
    desc: 'Yêu cầu máy, phạm vi sử dụng gói và đối tượng mua.',
    body: `
<h2>1. Sản phẩm</h2>
<p>Các gói trên website là sản phẩm số: bộ skill, script và hướng dẫn dùng với Claude Code để dựng hiệu ứng video. Không có sản phẩm vật lý.</p>
<h2>2. Yêu cầu để dùng được</h2>
<ul>
<li>Máy Mac hoặc Windows đã cài Claude Code, dùng gói Claude Pro trở lên (trả phí riêng cho Anthropic, không bao gồm trong giá gói).</li>
<li>Node.js, Python 3 và FFmpeg. README trong gói có lệnh cài từng bước.</li>
<li>Video người nói quay ổn định, mặt rõ để hiệu ứng bám mặt chạy tốt.</li>
</ul>
<p>Mỗi trang gói ghi rõ yêu cầu riêng nếu có. Vui lòng đọc trước khi mua.</p>
<h2>3. Phạm vi sử dụng</h2>
<ul>
<li>Bạn được dùng gói cho video của mình, kể cả video bán hàng hoặc làm cho khách.</li>
<li>Không bán lại, chia sẻ, đăng tải công khai file gói.</li>
</ul>
<h2>4. Đối tượng và khu vực</h2>
<p>Người mua cần từ đủ 18 tuổi, hoặc có sự đồng ý của cha mẹ, người giám hộ. Sản phẩm giao qua mạng nên áp dụng cho người mua ở mọi tỉnh thành; thanh toán cần tài khoản ngân hàng tại Việt Nam.</p>`,
  },
  {
    slug: 'giao-hang-hoan-tien',
    title: 'Giao hàng, đổi trả và hoàn tiền',
    desc: 'Cách nhận gói số, thời hạn link tải và các trường hợp được hoàn tiền.',
    body: `
<h2>1. Cách giao</h2>
<p>Gói được giao dưới dạng file zip qua link tải. Ngay khi tiền vào, trang thanh toán hiện nút tải và hệ thống gửi biên nhận kèm link vào email bạn điền, thường dưới 1 phút. Không có giao hàng vật lý, không phí giao.</p>
<p>Link tải dùng được 7 ngày, tối đa 5 lần. Hết hạn hoặc hết lượt, trả lời email biên nhận để nhận link mới, miễn phí.</p>
<h2>2. Không nhận được gói</h2>
<p>Xem mục Spam / Quảng cáo trong hộp thư trước. Sau 30 phút vẫn không thấy, liên hệ ${mail} hoặc <a href="${zalo}">nhóm Zalo</a> kèm mã đơn, mình gửi lại trong ngày làm việc.</p>
<h2>3. Đổi trả</h2>
<p>Đây là sản phẩm số, bạn nhận file ngay sau khi thanh toán nên không áp dụng đổi trả hay hoàn tiền vì đổi ý. Điều kiện này được hiện rõ và bạn phải tích đồng ý trước khi tạo đơn.</p>
<h2>4. Trường hợp được hoàn tiền</h2>
<ul>
<li>Đã thanh toán nhưng không nhận được gói và mình không gửi lại được trong 3 ngày làm việc.</li>
<li>Chuyển tiền hai lần cho cùng một đơn, hoặc chuyển dư.</li>
<li>File gói bị lỗi, không chạy được trên máy đáp ứng đủ yêu cầu ở trang <a href="../dieu-kien/">Điều kiện</a>, và mình không sửa được trong 7 ngày làm việc.</li>
</ul>
<p>Tiền hoàn được chuyển khoản về đúng tài khoản đã thanh toán, trong 7 ngày làm việc kể từ khi xác nhận đủ điều kiện hoàn.</p>`,
  },
  {
    slug: 'ho-tro',
    title: 'Hình thức hỗ trợ trực tuyến',
    desc: 'Các kênh hỏi đáp và hỗ trợ khi mua, cài và dùng gói.',
    body: `
<ul>
<li>Email: ${mail}, hoặc trả lời email biên nhận.</li>
${phoneLi}
<li>Nhóm Zalo hỏi đáp: <a href="${zalo}">bấm để vào nhóm</a>.</li>
${fb ? `<li>Facebook: <a href="${fb}">nhắn tin qua trang cá nhân</a>.</li>` : ''}
</ul>
<p>Thời gian hỗ trợ: 8:00 đến 21:00 hằng ngày. Tin nhắn ngoài giờ được trả lời vào sáng hôm sau.</p>`,
  },
];
