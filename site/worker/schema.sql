-- D1: wrangler d1 execute claudewithduy-shop --remote --file worker/schema.sql
CREATE TABLE IF NOT EXISTS orders (
  code TEXT PRIMARY KEY,          -- CWD + 6 ký tự, nằm trong nội dung chuyển khoản
  pack TEXT NOT NULL,
  amount INTEGER NOT NULL,
  name TEXT,
  email TEXT,
  phone TEXT,
  ip TEXT,                        -- 16 ký tự đầu SHA-256 của IP, để giới hạn số đơn chờ mỗi IP
  secret TEXT,                    -- trả cho trang thanh toán; chỉ ai có nó mới thấy link tải
  status TEXT NOT NULL DEFAULT 'pending',  -- pending | paid (đã nhận tiền) | delivered (đã gửi email)
  note TEXT,
  notify INTEGER NOT NULL DEFAULT 0,  -- 1 = đồng ý nhận email gói / hiệu ứng mới (DB cũ: migrate-mail.sql)
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  paid_at TEXT,
  delivered_at TEXT
);
-- DB có từ trước khi thêm cột ip: wrangler d1 execute claudewithduy-shop --remote --file worker/migrate-ip.sql
CREATE INDEX IF NOT EXISTS orders_pending ON orders (status, created_at);
-- Mọi giao dịch SePay báo về; id là id giao dịch của SePay nên webhook gửi lặp không xử lý hai lần.
-- code = NULL: không khớp đơn nào, xem tay.
CREATE TABLE IF NOT EXISTS payments (
  id INTEGER PRIMARY KEY,
  code TEXT,
  amount INTEGER,
  content TEXT,
  raw TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Link tải: hết hạn sau 7 ngày, tối đa 5 lượt. Gửi lại link = thêm dòng mới cho cùng đơn.
CREATE TABLE IF NOT EXISTS downloads (
  token TEXT PRIMARY KEY,
  code TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  uses INTEGER NOT NULL DEFAULT 0,
  max_uses INTEGER NOT NULL DEFAULT 5
);
-- Email hàng loạt (tools/notify_buyers.py xếp hàng, cron 10 phút gửi dần trong hạn mức ngày).
-- kind: update = báo cập nhật gói đã mua (gửi mọi người mua gói đó); promo = gói/hiệu ứng mới (chỉ người notify = 1).
-- html/plain có {{name}} và {{unsub}}, worker thay cho từng người.
CREATE TABLE IF NOT EXISTS campaigns (
  id INTEGER PRIMARY KEY,
  kind TEXT NOT NULL,
  pack TEXT,
  subject TEXT NOT NULL,
  html TEXT NOT NULL,
  plain TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Mỗi dòng một người nhận; UNIQUE nên xếp hàng lại cùng chiến dịch không gửi trùng.
-- status: pending | sent | failed (thử MAIL_TRIES lần không được); token = link huỷ nhận của riêng người đó.
CREATE TABLE IF NOT EXISTS mail_queue (
  id INTEGER PRIMARY KEY,
  campaign INTEGER NOT NULL,
  email TEXT NOT NULL,
  name TEXT,
  token TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'pending',
  tries INTEGER NOT NULL DEFAULT 0,
  error TEXT,
  sent_at TEXT,
  UNIQUE (campaign, email)
);
CREATE INDEX IF NOT EXISTS mail_queue_pending ON mail_queue (status, id);
CREATE INDEX IF NOT EXISTS mail_queue_sent ON mail_queue (sent_at);
-- Đã bấm huỷ nhận: không nhận email hàng loạt nào nữa (biên nhận đơn mới vẫn gửi).
CREATE TABLE IF NOT EXISTS unsubscribed (
  email TEXT PRIMARY KEY,
  at TEXT NOT NULL DEFAULT (datetime('now'))
);
