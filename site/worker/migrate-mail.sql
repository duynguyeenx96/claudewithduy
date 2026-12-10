-- Email hàng loạt cho khách đã mua (báo cập nhật gói, gói mới). Chạy 1 lần trên DB có sẵn:
--   npx wrangler d1 execute claudewithduy-shop --remote --file worker/migrate-mail.sql
-- notify = 1: khách tick "nhận email khi có hiệu ứng / gói mới" ở form mua (đồng ý nhận quảng cáo).
ALTER TABLE orders ADD COLUMN notify INTEGER NOT NULL DEFAULT 0;
