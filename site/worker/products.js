// Gói bán lẻ, giá VNĐ đã gồm thuế, phí. price = null: chưa có giá, /api/order từ chối.
// Có giá mà SALES_OPEN = "0" (wrangler.jsonc): site hiện giá nhưng chưa cho đặt mua.
export const PRODUCTS = {
  'fx-pack-3': { name: 'FX Pack 3 · FX Reel', price: null },
  'fx-pro-02': { name: 'FX Pro 02 · Reels Edit', price: null },
  'fx-pro-03': { name: 'FX Pro 03 · Thẻ sau đầu', price: 199000 },
  'fx-pro-04': { name: 'FX Pro 04 · Phễu cam', price: 199000 },
  'fx-pack-1-07': { name: 'FX Pack 1-07 · Raw → Final', price: 199000 },
  'fx-pro-05': { name: 'FX Pro 05 · So sánh Gốc / Đã dựng', price: 99000 },
  'fx-pro-06': { name: 'FX Pro 06 · Cảnh trám đồ hoạ', price: 99000 },
  'fx-pro-07': { name: 'FX Pro 07 · Sale BĐS', price: 199000 },
};
