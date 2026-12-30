Máy nghe tiếng Việt chạy trong trình duyệt, dùng cho trang `cong-cu/auto-caption`.

- `tinyasr.wasm`, `tinyasr-relaxed.wasm`: dựng từ https://github.com/dkaraush/tinyasr (commit c2e03f2, thư mục `web/wasm`, 1 luồng), Apache-2.0, giấy phép ở `LICENSE-tinyasr.txt`. Bản relaxed nhanh hơn, trình duyệt không hỗ trợ thì tự dùng bản thường.
- Model tiếng Việt và Silero VAD không nằm trong repo: `worker.ts` tải từ kho chính thức, ghim đúng một phiên bản.
- `captions.ts`: canh mốc giờ, chia màn, tìm và thay, xuất .srt/.txt. Kiểm tra: `node site/src/asr/captions.test.ts`.

Dựng lại wasm (cần Rust, target wasm32-unknown-unknown), chạy trong `web/wasm`:

    RUSTFLAGS="-C target-feature=+simd128 --remap-path-prefix=$HOME=/x" cargo build --release --target wasm32-unknown-unknown
    RUSTFLAGS="-C target-feature=+simd128,+relaxed-simd --remap-path-prefix=$HOME=/x" cargo build --release --target wasm32-unknown-unknown
