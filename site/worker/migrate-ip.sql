-- Chạy một lần cho DB đã có: thêm cột ip và index cho đếm/xoá đơn chờ.
ALTER TABLE orders ADD COLUMN ip TEXT;
CREATE INDEX IF NOT EXISTS orders_pending ON orders (status, created_at);
