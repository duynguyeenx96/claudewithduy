import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// SITE_URL / BASE_PATH đặt trong CI. Cloudflare Pages hoặc domain riêng: để BASE_PATH trống.
// GitHub Pages dạng user.github.io/claudewithduy: BASE_PATH=/claudewithduy
export default defineConfig({
  site: process.env.SITE_URL || 'https://claudewithduy.io.vn',
  base: process.env.BASE_PATH || '/',
  trailingSlash: 'ignore',
  // Đường ngắn để đọc trong Reel / gõ từ bio TikTok (bio chỉ có chữ, không bấm được).
  redirects: { '/phude': '/module/auto-caption/' },
  // ffmpeg.wasm (trang cong-cu/chuan-hoa-giong) tự tạo worker: không cho Vite gộp sẵn, kẻo dev server hỏng đường dẫn worker.
  vite: { optimizeDeps: { exclude: ['@ffmpeg/ffmpeg', '@ffmpeg/util'] } },
  integrations: [
    // Sinh sitemap-index.xml + sitemap-0.xml cho Google/Bing (bỏ trang 404).
    sitemap({ filter: (page) => !/\/(404|mua|phude)\/?$/.test(page) }),
  ],
});
