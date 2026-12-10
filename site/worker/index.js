// Worker của site: /api/* xử lý ở đây, còn lại trả file tĩnh trong dist.
//   POST /api/order          {pack, name, email, phone, agree, website, turnstile}  -> tạo đơn + QR + secret (chỉ khi SALES_OPEN = "1" và gói có giá)
//                            website = ô ẩn chặn bot; turnstile = token Cloudflare Turnstile (khi có TURNSTILE_SECRET);
//                            10 lần/phút/IP (ORDER_LIMIT); 429 khi một IP / cả site tạo quá nhiều đơn chờ
//   cron hằng ngày           -> xoá đơn chờ quá 3 ngày
//   GET  /api/order/:code?t=<secret>        -> trạng thái đơn; đã trả thì kèm link tải
//   POST /api/sepay                          -> webhook SePay (Authorization: Apikey <SEPAY_WEBHOOK_KEY>)
//   GET  /api/download/:token                -> tải zip của gói từ R2 (7 ngày, 5 lượt)
//   GET  /api/unsub?t=<token>                -> trang xác nhận huỷ nhận email hàng loạt; POST = huỷ (cả one-click của Gmail)
//   cron 10 phút                             -> gửi dần mail_queue (tools/notify_buyers.py xếp hàng), không vượt hạn mức ngày
// Tiền vào khớp đơn: tạo link tải, gửi biên nhận cho người mua, báo chủ shop. Tiền vào lạ: chỉ báo chủ shop.
// Biến: SALES_OPEN, DOWNLOADS_OPEN ("0" = khoá mọi link tải, không đụng R2), SEPAY_ACC, SEPAY_BANK, SITE_URL, MAIL_FROM (vars);
//       MAIL_DAILY_CAP (hạn mức gói Resend/ngày), MAIL_RESERVE (chừa cho biên nhận đơn trong ngày);
//       SEPAY_WEBHOOK_KEY, RESEND_API_KEY, NOTIFY_EMAIL, TURNSTILE_SECRET (secret). R2: FILES, file <pack>.zip.
import { PRODUCTS } from './products.js';

const CODE_RE = /CWD[A-Z0-9]{6}/;
const ALPHA = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const LINK_DAYS = 7;
const MAIL_TRIES = 3;
// Chống spam form mua: cùng email + số điện thoại + gói còn đơn chờ trong REUSE_MIN phút thì trả lại đơn đó;
// mỗi IP tối đa IP_MAX đơn chờ mỗi giờ, cả site tối đa ALL_MAX; đơn chờ quá PENDING_DAYS ngày bị cron xoá.
const REUSE_MIN = 30;
const IP_MAX = 5;
const ALL_MAX = 300;
const PENDING_DAYS = 3;
// QR ủng hộ trên site (public/qr/bank.png) có sẵn nội dung "Ung ho Duy ly cafe".
const DONATE_RE = /UNGHO|CAFE|COFFEE/;
// Nhóm Zalo, giống site.zalo trong src/data/modules.json; ảnh QR lấy từ /qr/zalo.png của site.
const ZALO_LINK = 'https://zaloapp.com/qr/g/nhc375qne8derj2qluti';

const json = (data, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });
const text = (s, status) => new Response(s, { status, headers: { 'content-type': 'text/plain; charset=utf-8', 'cache-control': 'no-store' } });

function newCode() {
  const b = crypto.getRandomValues(new Uint8Array(6));
  return 'CWD' + Array.from(b, x => ALPHA[x % ALPHA.length]).join('');
}
const randHex = n => Array.from(crypto.getRandomValues(new Uint8Array(n)), x => x.toString(16).padStart(2, '0')).join('');

function sameKey(a, b) {
  const enc = new TextEncoder(), x = enc.encode(a), y = enc.encode(b);
  if (x.length !== y.length) return false;
  let d = 0;
  for (let i = 0; i < x.length; i++) d |= x[i] ^ y[i];
  return d === 0;
}

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const vnd = n => Number(n).toLocaleString('vi-VN') + 'đ';
// D1 lưu giờ UTC dạng 'YYYY-MM-DD HH:MM:SS'; email hiện giờ Việt Nam.
const vnTime = utc => new Date(utc.replace(' ', 'T') + 'Z').toLocaleString('vi-VN', { timeZone: 'Asia/Ho_Chi_Minh', hour12: false });

async function createOrder(req, env) {
  if (env.SALES_OPEN !== '1') return json({ error: 'chưa mở' }, 403);
  let body;
  try { body = await req.json(); } catch { return json({ error: 'body không hợp lệ' }, 400); }
  const p = PRODUCTS[body.pack];
  if (!p || !p.price) return json({ error: 'chưa mở' }, 403);
  const email = String(body.email || '').trim().slice(0, 200);
  const name = String(body.name || '').trim().replace(/\s+/g, ' ').slice(0, 100);
  const phone = String(body.phone || '').replace(/[\s.\-()]/g, '').replace(/^\+84/, '0');
  if (name.length < 2) return json({ error: 'tên không hợp lệ' }, 400);
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return json({ error: 'email không hợp lệ' }, 400);
  if (!/^0\d{9,10}$/.test(phone)) return json({ error: 'số điện thoại không hợp lệ' }, 400);
  if (body.agree !== true) return json({ error: 'chưa đồng ý điều kiện' }, 400);
  const notify = body.notify === true ? 1 : 0; // ô tick không bắt buộc, mặc định không tick
  if (!env.SEPAY_ACC || !env.SEPAY_BANK) return json({ error: 'chưa cấu hình tài khoản nhận' }, 503);
  // Ô ẩn "website": người thật không thấy nên để trống, bot điền hết mọi ô.
  if (String(body.website || '').trim()) return json({ error: 'thử lại' }, 400);
  if (!(await turnstileOk(body.turnstile, req, env))) return json({ error: 'xác minh' }, 400);
  const reply = (code, secret, amount) => json({ code, secret, amount, qr: `https://qr.sepay.vn/img?acc=${encodeURIComponent(env.SEPAY_ACC)}&bank=${encodeURIComponent(env.SEPAY_BANK)}&amount=${amount}&des=${code}`, acc: env.SEPAY_ACC, bank: env.SEPAY_BANK });
  // Bấm lại / gửi lại form: dùng đơn chờ cũ, không tạo đơn mới. Cần khớp cả email lẫn số điện thoại
  // để người khác chỉ biết email không lấy được mã đơn của người mua.
  const old = await env.DB.prepare(`SELECT code, secret, amount FROM orders WHERE pack = ? AND email = ? AND phone = ? AND status = 'pending' AND created_at > datetime('now', '-${REUSE_MIN} minutes') ORDER BY created_at DESC LIMIT 1`)
    .bind(body.pack, email, phone).first();
  if (old) {
    if (notify) await env.DB.prepare('UPDATE orders SET notify = 1 WHERE code = ?').bind(old.code).run();
    return reply(old.code, old.secret, old.amount);
  }
  const ip = await ipKey(req);
  const n = await env.DB.prepare("SELECT COUNT(*) AS all_n, SUM(ip = ?) AS ip_n FROM orders WHERE status = 'pending' AND created_at > datetime('now', '-1 hour')").bind(ip).first();
  if ((n?.ip_n || 0) >= IP_MAX || (n?.all_n || 0) >= ALL_MAX) return json({ error: 'tạo nhiều đơn quá' }, 429);
  const secret = randHex(16);
  let code;
  for (let i = 0; i < 5; i++) {
    code = newCode();
    const r = await env.DB.prepare('INSERT OR IGNORE INTO orders (code, pack, amount, email, secret, name, phone, ip, notify) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)')
      .bind(code, body.pack, p.price, email, secret, name, phone, ip, notify).run();
    if (r.meta.changes) break;
    code = null;
  }
  if (!code) return json({ error: 'thử lại' }, 500);
  return reply(code, secret, p.price);
}

// Cloudflare Turnstile: form gửi token của ô xác minh, kiểm lại với Cloudflare. Chưa đặt TURNSTILE_SECRET thì bỏ qua.
async function turnstileOk(token, req, env) {
  if (!env.TURNSTILE_SECRET) return true;
  if (!token || typeof token !== 'string' || token.length > 2048) return false;
  const f = new FormData();
  f.append('secret', env.TURNSTILE_SECRET);
  f.append('response', token);
  const ip = req.headers.get('cf-connecting-ip');
  if (ip) f.append('remoteip', ip);
  try {
    const r = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', { method: 'POST', body: f });
    return (await r.json()).success === true;
  } catch (e) {
    console.error('turnstile', e);
    return false;
  }
}

// Không lưu IP thật: chỉ 16 ký tự đầu của SHA-256, đủ để đếm đơn theo IP.
async function ipKey(req) {
  const ip = req.headers.get('cf-connecting-ip') || '';
  if (!ip) return null;
  const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(`cwd:${ip}`));
  return Array.from(new Uint8Array(h).slice(0, 8), x => x.toString(16).padStart(2, '0')).join('');
}

// Cron hằng ngày: xoá đơn chưa trả quá PENDING_DAYS ngày. Tiền về muộn cho đơn đã xoá vẫn được ghi ở payments và báo chủ shop.
async function cleanup(env) {
  const r = await env.DB.prepare(`DELETE FROM orders WHERE status = 'pending' AND created_at < datetime('now', '-${PENDING_DAYS} days')`).run();
  console.log('cleanup: xoá', r.meta.changes, 'đơn chờ cũ');
}

async function getOrder(code, t, env) {
  const o = await env.DB.prepare('SELECT code, pack, amount, status, secret FROM orders WHERE code = ?').bind(code).first();
  if (!o) return json({ error: 'không có đơn' }, 404);
  const out = { code: o.code, pack: o.pack, amount: o.amount, status: o.status };
  if (o.status !== 'pending' && o.secret && t && sameKey(t, o.secret)) {
    const d = await env.DB.prepare("SELECT token FROM downloads WHERE code = ? AND expires_at > datetime('now') AND uses < max_uses ORDER BY expires_at DESC LIMIT 1").bind(code).first();
    if (d) out.download = `${env.SITE_URL}/api/download/${d.token}`;
  }
  return json(out);
}

async function newLink(code, env) {
  const token = randHex(24);
  await env.DB.prepare(`INSERT INTO downloads (token, code, expires_at) VALUES (?, ?, datetime('now', '+${LINK_DAYS} days'))`).bind(token, code).run();
  return `${env.SITE_URL}/api/download/${token}`;
}

async function download(token, env) {
  if (env.DOWNLOADS_OPEN === '0') return text('Tạm dừng tải trong ít phút. Link của bạn vẫn giữ nguyên, thử lại sau nhé.', 503);
  const d = await env.DB.prepare('SELECT d.code, d.uses, d.max_uses, d.expires_at > datetime(\'now\') AS live, o.pack FROM downloads d JOIN orders o ON o.code = d.code WHERE d.token = ?').bind(token).first();
  if (!d) return text('Link không đúng.', 404);
  if (!d.live || d.uses >= d.max_uses) return text('Link đã hết hạn hoặc hết lượt tải. Trả lời email biên nhận để nhận link mới.', 410);
  const obj = env.FILES && await env.FILES.get(`${d.pack}.zip`);
  if (!obj) return text('File đang được cập nhật, thử lại sau ít phút.', 503);
  await env.DB.prepare('UPDATE downloads SET uses = uses + 1 WHERE token = ?').bind(token).run();
  return new Response(obj.body, {
    headers: { 'content-type': 'application/zip', 'content-disposition': `attachment; filename="${d.pack}.zip"`, 'content-length': String(obj.size), 'cache-control': 'no-store' },
  });
}

async function sendMail(env, to, subject, html, plain, replyTo) {
  if (!env.RESEND_API_KEY || !to) return 'không có RESEND_API_KEY hoặc người nhận';
  const r = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { authorization: `Bearer ${env.RESEND_API_KEY}`, 'content-type': 'application/json' },
    body: JSON.stringify({ from: env.MAIL_FROM, to: [to], subject, html, text: plain, ...(replyTo ? { reply_to: replyTo } : {}) }),
  });
  return r.ok ? null : `resend ${r.status}: ${(await r.text()).slice(0, 300)}`;
}

// ---- Email hàng loạt ----
// Resend gói free giới hạn số mail mỗi ngày (tính cả biên nhận). Cron mỗi 10 phút lấy tối đa phần còn lại của hôm nay
// (giờ UTC, như Resend): MAIL_DAILY_CAP - MAIL_RESERVE - số mail hàng loạt đã gửi hôm nay - số mail đơn đã gửi hôm nay.
// Hết hạn mức thì để đó, hôm sau gửi tiếp. Mỗi lần gọi API batch tối đa 100 mail.
async function drainQueue(env) {
  if (!env.RESEND_API_KEY) return;
  const cap = Number(env.MAIL_DAILY_CAP || 100), reserve = Number(env.MAIL_RESERVE || 20);
  const today = await env.DB.prepare(`SELECT
      (SELECT COUNT(*) FROM mail_queue WHERE sent_at >= date('now')) AS bulk,
      (SELECT COUNT(*) FROM orders WHERE delivered_at >= date('now')) AS orders_n`).first();
  // mỗi đơn gửi 2 mail: biên nhận cho khách + báo chủ shop
  const room = Math.min(100, cap - reserve - (today?.bulk || 0) - 2 * (today?.orders_n || 0));
  if (room <= 0) return;
  const { results } = await env.DB.prepare(`SELECT q.id, q.email, q.name, q.token, c.pack, c.subject, c.html, c.plain
      FROM mail_queue q JOIN campaigns c ON c.id = q.campaign
      WHERE q.status = 'pending' AND q.email NOT IN (SELECT email FROM unsubscribed)
      ORDER BY q.id LIMIT ?`).bind(room).all();
  if (!results.length) return;
  // {{download}}: thư update của gói zip trả phí, mỗi người một link tải mới theo đơn đã trả gần nhất của gói đó
  for (const r of results) {
    if (!r.html.includes('{{download}}')) continue;
    const o = await env.DB.prepare("SELECT code FROM orders WHERE lower(trim(email)) = ? AND pack = ? AND status IN ('paid','delivered') ORDER BY created_at DESC LIMIT 1").bind(r.email, r.pack).first();
    r.download = o ? await newLink(o.code, env) : `${env.SITE_URL}/`; // thư thử (@owner) không có đơn
  }
  const fill = (tpl, r, e) => tpl.replaceAll('{{name}}', e(r.name || 'bạn')).replaceAll('{{unsub}}', `${env.SITE_URL}/api/unsub?t=${r.token}`).replaceAll('{{download}}', r.download || '');
  // email '@owner' = thư gửi thử của notify_buyers.py --test, gửi tới NOTIFY_EMAIL (chủ shop)
  const mails = results.map(r => ({
    from: env.MAIL_FROM, to: [r.email === '@owner' ? env.NOTIFY_EMAIL : r.email], subject: r.subject,
    html: fill(r.html, r, esc), text: fill(r.plain, r, x => x),
    ...(env.NOTIFY_EMAIL ? { reply_to: env.NOTIFY_EMAIL } : {}),
    headers: { 'List-Unsubscribe': `<${env.SITE_URL}/api/unsub?t=${r.token}>`, 'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click' },
  }));
  const res = await fetch('https://api.resend.com/emails/batch', {
    method: 'POST',
    headers: { authorization: `Bearer ${env.RESEND_API_KEY}`, 'content-type': 'application/json' },
    body: JSON.stringify(mails),
  });
  const ids = results.map(r => r.id), marks = ids.map(() => '?').join(',');
  if (res.ok) {
    await env.DB.prepare(`UPDATE mail_queue SET status = 'sent', sent_at = datetime('now'), error = NULL WHERE id IN (${marks})`).bind(...ids).run();
    console.log('mail: gửi', ids.length);
  } else {
    // 429 = hết hạn mức phía Resend: không tính là lần thử hỏng, để lần sau.
    const err = `resend ${res.status}: ${(await res.text()).slice(0, 300)}`;
    console.error('mail', err);
    if (res.status !== 429) await env.DB.prepare(`UPDATE mail_queue SET tries = tries + 1, error = ?, status = CASE WHEN tries + 1 >= ${MAIL_TRIES} THEN 'failed' ELSE status END WHERE id IN (${marks})`).bind(err, ...ids).run();
  }
}

const page = (title, body, status = 200) => new Response(`<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>${title}</title></head>
<body style="font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#F6F3EC;color:#1a1a1a;max-width:480px;margin:12vh auto;padding:0 24px;line-height:1.6">${body}
<p style="margin-top:32px"><a href="/" style="color:#A93B0D">claudewithduy.io.vn</a></p></body></html>`, { status, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } });

// GET chỉ hiện nút xác nhận (trình quét link của hộp thư hay tự mở link, không được huỷ hộ); POST mới huỷ.
async function unsub(req, url, env) {
  const t = url.searchParams.get('t') || '';
  const r = /^[0-9a-f]{32}$/.test(t) && await env.DB.prepare('SELECT email FROM mail_queue WHERE token = ?').bind(t).first();
  if (!r) return page('Link không đúng', '<p>Link huỷ nhận không đúng hoặc đã cũ. Trả lời thẳng email bạn nhận được, mình huỷ giúp.</p>', 404);
  if (req.method === 'POST') {
    await env.DB.prepare('INSERT OR IGNORE INTO unsubscribed (email) VALUES (?)').bind(r.email).run();
    await env.DB.prepare('UPDATE orders SET notify = 0 WHERE lower(trim(email)) = ?').bind(r.email).run();
    return page('Đã huỷ nhận', `<h1 style="font-size:22px">Đã huỷ nhận email</h1><p>${esc(r.email)} sẽ không nhận email thông báo nữa. Biên nhận khi bạn mua gói mới vẫn được gửi bình thường.</p>`);
  }
  return page('Huỷ nhận email', `<h1 style="font-size:22px">Huỷ nhận email thông báo?</h1><p>${esc(r.email)} sẽ không nhận email về bản cập nhật và hiệu ứng mới nữa.</p>
<form method="post"><button style="font:inherit;background:#1a1a1a;color:#fff;border:0;border-radius:6px;padding:12px 20px;cursor:pointer">Huỷ nhận</button></form>`);
}

function receipt(o, p, link, t, env) {
  const rows = [
    ['Mã đơn', o.code], ['Gói', p.name], ['Số tiền', vnd(o.amount)],
    ['Thời gian', vnTime(o.paid_at)], ['Mã giao dịch', t.referenceCode || t.id],
  ];
  const html = `<div style="font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:520px;margin:0 auto;color:#1a1a1a;line-height:1.55">
<p>Chào ${esc(o.name || 'bạn')},</p>
<p>Mình đã nhận được tiền cho đơn <b>${esc(o.code)}</b>. Cảm ơn bạn đã ủng hộ.</p>
<p style="margin:24px 0"><a href="${esc(link)}" style="background:#c2410c;color:#fff;text-decoration:none;padding:12px 20px;border-radius:6px;display:inline-block">Tải ${esc(p.name)}</a></p>
<p style="font-size:14px;color:#555">Link dùng được ${LINK_DAYS} ngày, tối đa 5 lần tải. Hết hạn thì trả lời email này, mình gửi link mới.</p>
<h3 style="font-size:15px;margin:28px 0 8px">Biên nhận thanh toán</h3>
<table style="border-collapse:collapse;font-size:14px;width:100%">${rows.map(([k, v]) => `<tr><td style="padding:6px 0;color:#666;border-bottom:1px solid #eee">${k}</td><td style="padding:6px 0;text-align:right;border-bottom:1px solid #eee">${esc(v)}</td></tr>`).join('')}</table>
<p style="font-size:14px;margin-top:24px">Cách cài có trong file README trong gói. Kẹt chỗ nào cứ trả lời email này.</p>
<div style="margin:28px 0;padding:16px;border:1px solid #eee;border-radius:8px;text-align:center">
<p style="margin:0 0 4px;font-weight:600">Vào nhóm Zalo</p>
<p style="margin:0 0 12px;font-size:14px;color:#555">Hỏi cách dùng, xem hiệu ứng mới, góp ý cho gói.</p>
<a href="${ZALO_LINK}"><img src="${env.SITE_URL}/qr/zalo.png" width="160" height="160" alt="Mã QR nhóm Zalo" style="display:block;margin:0 auto 12px;border:0"></a>
<a href="${ZALO_LINK}" style="font-size:14px;color:#c2410c">Đang xem trên điện thoại? Bấm vào đây để vào nhóm</a>
</div>
<p>Duy<br><a href="https://claudewithduy.io.vn" style="color:#c2410c">claudewithduy.io.vn</a></p>
<p style="font-size:12px;color:#999;margin-top:28px">Đây là biên nhận thanh toán, không phải hoá đơn điện tử.</p>
</div>`;
  const plain = `Chào ${o.name || 'bạn'},\n\nMình đã nhận được tiền cho đơn ${o.code}. Cảm ơn bạn đã ủng hộ.\n\nTải ${p.name}: ${link}\n(Link dùng được ${LINK_DAYS} ngày, tối đa 5 lần tải. Hết hạn thì trả lời email này.)\n\nBIÊN NHẬN THANH TOÁN\n${rows.map(([k, v]) => `${k}: ${v}`).join('\n')}\n\nVào nhóm Zalo (hỏi cách dùng, xem hiệu ứng mới): ${ZALO_LINK}\n\nDuy\nclaudewithduy.io.vn\n\nĐây là biên nhận thanh toán, không phải hoá đơn điện tử.`;
  return { html, plain };
}

// Chạy sau khi đã trả 200 cho SePay.
async function afterPayment(t, code, paid, env) {
  const amount = Math.round(Number(t.transferAmount) || 0);
  if (paid) {
    const o = await env.DB.prepare('SELECT * FROM orders WHERE code = ?').bind(code).first();
    const p = PRODUCTS[o.pack] || { name: o.pack };
    const link = await newLink(code, env);
    const m = receipt(o, p, link, t, env);
    const err = await sendMail(env, o.email, `Biên nhận ${o.code} · ${p.name}`, m.html, m.plain, env.NOTIFY_EMAIL);
    if (err) await env.DB.prepare('UPDATE orders SET note = ? WHERE code = ?').bind(err, code).run();
    else await env.DB.prepare("UPDATE orders SET status = 'delivered', delivered_at = datetime('now') WHERE code = ?").bind(code).run();
    const s = `Đơn mới ${o.code} · ${p.name} · ${vnd(amount)}`;
    const body = `Khách: ${o.name || ''} · ${o.email} · ${o.phone || ''}\nGói: ${p.name}\nSố tiền: ${vnd(amount)}\nNội dung CK: ${t.content || ''}\nEmail biên nhận: ${err ? 'LỖI, ' + err : 'đã gửi'}`;
    await sendMail(env, env.NOTIFY_EMAIL, s, `<pre style="font:14px/1.5 monospace">${esc(body)}</pre>`, body);
  } else if (!code && DONATE_RE.test(`${t.content || ''} ${t.description || ''}`.toUpperCase().replace(/[^A-Z0-9]/g, ''))) {
    const body = `Số tiền: ${vnd(amount)}\nNội dung CK: ${t.content || ''}\nMã giao dịch: ${t.referenceCode || t.id}`;
    await sendMail(env, env.NOTIFY_EMAIL, `Có người ủng hộ ly cà phê ☕ ${vnd(amount)}`, `<pre style="font:14px/1.5 monospace">${esc(body)}</pre>`, body);
  } else {
    const why = code ? `có mã ${code} nhưng không khớp đơn đang chờ (sai số tiền, đơn đã trả, hoặc không có đơn)` : 'không có mã đơn';
    const body = `Số tiền: ${vnd(amount)}\nNội dung CK: ${t.content || ''}\nMã giao dịch: ${t.referenceCode || t.id}\nLý do: ${why}`;
    await sendMail(env, env.NOTIFY_EMAIL, `Tiền vào cần xem tay · ${vnd(amount)}`, `<pre style="font:14px/1.5 monospace">${esc(body)}</pre>`, body);
  }
}

async function sepay(req, env, ctx) {
  const auth = req.headers.get('authorization') || '';
  if (!env.SEPAY_WEBHOOK_KEY || !sameKey(auth, `Apikey ${env.SEPAY_WEBHOOK_KEY}`)) return json({ success: false }, 401);
  let t;
  try { t = await req.json(); } catch { return json({ success: false }, 400); }
  if (t.transferType !== 'in' || !t.id) return json({ success: true });
  const amount = Math.round(Number(t.transferAmount) || 0);
  // Ngân hàng hay bỏ dấu cách/gạch hoặc đổi hoa thường, nên tìm mã trên chuỗi đã làm sạch.
  const flat = `${t.code || ''} ${t.content || ''} ${t.description || ''}`.toUpperCase().replace(/[^A-Z0-9]/g, '');
  const code = (flat.match(CODE_RE) || [])[0] || null;
  const ins = await env.DB.prepare('INSERT OR IGNORE INTO payments (id, code, amount, content, raw) VALUES (?, ?, ?, ?, ?)')
    .bind(t.id, code, amount, String(t.content || ''), JSON.stringify(t).slice(0, 4000)).run();
  if (!ins.meta.changes) return json({ success: true }); // đã xử lý giao dịch này
  let paid = false;
  if (code) {
    const up = await env.DB.prepare("UPDATE orders SET status = 'paid', paid_at = datetime('now') WHERE code = ? AND status = 'pending' AND amount <= ?")
      .bind(code, amount).run();
    paid = up.meta.changes > 0;
  }
  ctx.waitUntil(afterPayment(t, code, paid, env).catch(e => console.error('afterPayment', code, e)));
  return json({ success: true });
}

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url), { pathname } = url;
    if (pathname === '/api/sepay' && req.method === 'POST') return sepay(req, env, ctx);
    if (pathname === '/api/order' && req.method === 'POST') {
      // Rate limit của Workers (wrangler.jsonc ratelimits): mỗi IP tối đa 10 lần bấm tạo đơn mỗi phút.
      const ip = req.headers.get('cf-connecting-ip');
      if (env.ORDER_LIMIT && ip && !(await env.ORDER_LIMIT.limit({ key: ip })).success) return json({ error: 'tạo nhiều đơn quá' }, 429);
      return createOrder(req, env);
    }
    let m = pathname.match(/^\/api\/order\/(CWD[A-Z0-9]{6})$/);
    if (m && req.method === 'GET') return getOrder(m[1], url.searchParams.get('t'), env);
    m = pathname.match(/^\/api\/download\/([0-9a-f]{48})$/);
    if (m && req.method === 'GET') return download(m[1], env);
    if (pathname === '/api/unsub' && (req.method === 'GET' || req.method === 'POST')) return unsub(req, url, env);
    if (pathname.startsWith('/api/')) return json({ error: 'not found' }, 404);
    return env.ASSETS.fetch(req);
  },
  async scheduled(event, env, ctx) {
    // "0 20 * * *" (03:00 VN): dọn đơn chờ; "*/10 * * * *": gửi dần hàng đợi email.
    if (event.cron === '0 20 * * *') ctx.waitUntil(cleanup(env));
    ctx.waitUntil(drainQueue(env).catch(e => console.error('drainQueue', e)));
  },
};
