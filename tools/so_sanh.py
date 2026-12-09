#!/usr/bin/env python3
"""Bản khoe Gốc / Đã dựng 9:16: nền tối có vệt sáng, Gốc nhỏ bên trái, Đã dựng lớn bên phải, chân trang.

  PY tools/so_sanh.py goc.mp4 da-dung.mp4 out.mp4 [--pad-in 2.37 --pad-out 2.37] [--accent FFC928]
     [--goc GỐC --dung "ĐÃ DỰNG"] [--wide out169.mp4] [--square out1x1.mp4]

--pad-in/--pad-out: bản Đã dựng có đoạn flicker mở/kết (tools/flicker_loop.py) thì bản Gốc
giữ khung đầu/cuối đúng chừng đó giây cho khớp thời gian. Tiếng lấy từ bản Đã dựng.
--wide: xuất thêm bản 16:9 (hai khung đặt cạnh nhau) cho trang site.
--square: xuất thêm bản 1:1 cho Facebook: nguyên bố cục 9:16 (theo reel mẫu RAW/FINAL) thu lại đặt giữa khung vuông.
"""
import argparse, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, 'plugins/fx-pack-1/skills/effects/fonts')
BLACK = os.path.join(FONTS, 'BeVietnamPro-Black.ttf')


def hexrgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def glow_text(img, xy, s, size, fill, glow=None, anchor='ms'):
    f = ImageFont.truetype(BLACK, size)
    if glow:
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).text(xy, s, font=f, fill=glow + (200,), anchor=anchor)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(size * 0.35)))
    ImageDraw.Draw(img).text(xy, s, font=f, fill=fill, anchor=anchor)


def background(W, H, cards, labels, accent, footer, style='dark'):
    if style == 'grid':  # nền xám kẻ ô (QUAY-07)
        bg = Image.new('RGBA', (W, H), (38, 38, 40, 255)); dg = ImageDraw.Draw(bg); step = W // 18
        for x in range(0, W, step): dg.line([(x, 0), (x, H)], fill=(52, 52, 55, 255), width=2)
        for y in range(0, H, step): dg.line([(0, y), (W, y)], fill=(52, 52, 55, 255), width=2)
        vg = Image.new('L', (W, H), 0); ImageDraw.Draw(vg).ellipse([-W * .3, -H * .1, W * 1.3, H * 1.1], fill=255)
        bg = Image.composite(bg, Image.new('RGBA', (W, H), (16, 16, 18, 255)), vg.filter(ImageFilter.GaussianBlur(W * .15)))
        return _cards_labels(bg, W, H, cards, labels, accent, footer)
    bg = Image.new('RGBA', (W, H), (22, 22, 26, 255))
    # vệt sáng chéo mềm như ánh đèn qua rèm
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i, a in enumerate((26, 18, 14)):
        x = W * (0.05 + 0.32 * i)
        d.polygon([(x, 0), (x + W * 0.16, 0), (x - W * 0.35, H * 0.62), (x - W * 0.51, H * 0.62)], fill=(255, 255, 255, a))
    bg.alpha_composite(lay.filter(ImageFilter.GaussianBlur(W * 0.04)))
    vg = Image.new('L', (W, H), 0); ImageDraw.Draw(vg).ellipse([-W * .3, -H * .1, W * 1.3, H * 1.1], fill=255)
    bg = Image.composite(bg, Image.new('RGBA', (W, H), (8, 8, 10, 255)), vg.filter(ImageFilter.GaussianBlur(W * .15)))
    return _cards_labels(bg, W, H, cards, labels, accent, footer)


def _cards_labels(bg, W, H, cards, labels, accent, footer):
    # bóng đổ dưới thẻ
    for (x, y, w, h, r) in cards:
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x + 10, y + 24, x + w + 10, y + h + 24], r, fill=(0, 0, 0, 170))
        bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(28)))
    for (s, x, y, size, col, glow) in labels:
        glow_text(bg, (x, y), s, size, col, glow)
    if footer:
        t1, t2, fy = footer[:3]; k = footer[3] if len(footer) > 3 else 1.0
        glow_text(bg, (W / 2, fy), t1, int(1080 * 0.04 * k), accent + (255,), accent)
        f = ImageFont.truetype(os.path.join(FONTS, 'Inter.ttf'), int(1080 * 0.022 * k))
        ImageDraw.Draw(bg).text((W / 2, fy + 1080 * 0.045 * k), t2, font=f, fill=(230, 230, 230, 255), anchor='ms')
    return bg


def mask(w, h, r, path):
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255); m.save(path)


def build(goc, dung, out, W, H, cards, labels, accent, footer, pin, pout, crf, style='dark'):
    tmp = tempfile.mkdtemp()
    background(W, H, [c + (c[2] * 0.06,) for c in cards], labels, accent, footer, style).convert('RGB').save(f'{tmp}/bg.png')
    (gx, gy, gw, gh), (dx, dy, dw, dh) = cards
    mask(gw, gh, int(gw * 0.06), f'{tmp}/mg.png'); mask(dw, dh, int(dw * 0.06), f'{tmp}/md.png')
    pad = f'tpad=start_mode=clone:start_duration={pin}:stop_mode=clone:stop_duration={pout},' if pin or pout else ''
    fc = (f'[1:v]{pad}scale={gw}:{gh}:force_original_aspect_ratio=increase,crop={gw}:{gh},format=rgba[g0];[3:v]format=gray[mg];[g0][mg]alphamerge[g];'
          f'[2:v]scale={dw}:{dh}:force_original_aspect_ratio=increase,crop={dw}:{dh},format=rgba[d0];[4:v]format=gray[md];[d0][md]alphamerge[d];'
          f'[0:v][g]overlay={gx}:{gy}:shortest=0[b1];[b1][d]overlay={dx}:{dy}:shortest=1,format=yuv420p[v]')
    dur = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', dung]).decode().strip()
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-t', dur, '-loop', '1', '-i', f'{tmp}/bg.png', '-i', goc, '-i', dung,
                           '-loop', '1', '-i', f'{tmp}/mg.png', '-loop', '1', '-i', f'{tmp}/md.png',
                           '-filter_complex', fc, '-map', '[v]', '-map', '2:a', '-t', dur, '-c:v', 'libx264', '-crf', crf,
                           '-preset', 'medium', '-c:a', 'copy', '-movflags', '+faststart', out])
    print('xong:', out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('goc'); ap.add_argument('dung'); ap.add_argument('out')
    ap.add_argument('--pad-in', type=float, default=0); ap.add_argument('--pad-out', type=float, default=0)
    ap.add_argument('--accent', default='FFC928'); ap.add_argument('--goc-label', default='GỐC'); ap.add_argument('--dung-label', default='ĐÃ DỰNG')
    ap.add_argument('--footer', default='Claude with Duy|claudewithduy.io.vn')
    ap.add_argument('--wide'); ap.add_argument('--square'); ap.add_argument('--crf', default='18'); ap.add_argument('--bg', choices=['dark', 'grid'], default='dark')
    a = ap.parse_args()
    acc = hexrgb(a.accent); t1, t2 = a.footer.split('|')
    W, H = 1080, 1920
    g = (110, 650, 380, 676); d = (470, 540, 500, 889)
    labels = [(a.goc_label, g[0] + g[2] / 2, g[1] - 26, 50, (255, 255, 255, 255), None),
              (a.dung_label, d[0] + d[2] / 2, d[1] - 30, 72, acc + (255,), acc)]
    build(a.goc, a.dung, a.out, W, H, [g, d], labels, acc, (t1, t2, 1560), a.pad_in, a.pad_out, a.crf, a.bg)
    if a.square:
        # khối nội dung 9:16 chạy từ đỉnh chữ ĐÃ DỰNG (~455) tới hết chân trang (~1615), tâm y 1035
        k, cy = 0.86, 1035
        T = lambda x, y: (round(540 + (x - 540) * k), round(540 + (y - cy) * k))
        sq = lambda c: T(c[0], c[1]) + (round(c[2] * k), round(c[3] * k))
        gs, ds = sq(g), sq(d)
        labels = [(a.goc_label, gs[0] + gs[2] / 2, gs[1] - round(26 * k), round(50 * k), (255, 255, 255, 255), None),
                  (a.dung_label, ds[0] + ds[2] / 2, ds[1] - round(30 * k), round(72 * k), acc + (255,), acc)]
        build(a.goc, a.dung, a.square, 1080, 1080, [gs, ds], labels, acc, (t1, t2, T(0, 1560)[1], k), a.pad_in, a.pad_out, a.crf, a.bg)
    if a.wide:
        W, H = 1920, 1080
        g = (420, 236, 405, 720); d = (900, 130, 500, 889)
        labels = [(a.goc_label, g[0] + g[2] / 2, g[1] - 22, 44, (255, 255, 255, 255), None),
                  (a.dung_label, d[0] + d[2] / 2, d[1] - 22, 60, acc + (255,), acc)]
        build(a.goc, a.dung, a.wide, W, H, [g, d], labels, acc, None, a.pad_in, a.pad_out, a.crf, a.bg)


if __name__ == '__main__':
    main()
