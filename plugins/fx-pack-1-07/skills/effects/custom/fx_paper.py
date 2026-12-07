#!/usr/bin/env python3
"""paper-word: phong lui thanh nen giay sang, tung cum chu chay theo loi noi - mot chu dan nho nghieng
+ mot tu that to mau xanh ngoc noi khoi nam SAU dau, hien ra tu hat bui roi tan thanh hat (Claude with Duy, 2026-12-03).

text = cac cum ngan cach bang ';', moi cum 'chu nho|CHU TO' (chu nho co the bo trong)
at   = giay video luc moi cum bat dau, ngan cach bang ';' (thieu thi chia deu)
Chu to qua ngan (dau che gan het) tu nhich len cho toi khi lo >= show (mac dinh 0.62).

Nap tu fx_vi.py. Chay rieng:
  python custom/fx_vi.py paper-word in.mp4 out.mp4 --start 0 --end 2.4 \
         --text "mình là|DUY;mình làm|VIDEO;bằng|AI" --opt at="0;1.0;1.66"
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts'))
import fx  # noqa: E402
from fx import effect, clamp, ease_out, font, cached, head_top, rgb  # noqa: E402
import numpy as np  # noqa: E402
import cv2  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

fx.FONT['vnb'] = os.path.join(fx.ROOT, 'fonts', 'BeVietnamPro-Black.ttf')
fx.ALIASES.update({'paper': 'paper-word'})
TEAL = (38, 196, 166)


def _italic(im, k=0.16):
    w, h = im.size; dx = int(k * h)
    return im.transform((w + dx, h), Image.AFFINE, (1, k, -dx, 0, 1, 0), Image.BICUBIC)


def _big_word(s, max_w, start, col):
    """Chu to: gradient xanh ngoc tu sang xuong dam, khoi noi (cac lop dam lech xuong-phai), bong mem."""
    kind = 'vnb'; size = start
    while size > 20 and font(kind, size).getlength(s) > max_w: size = int(size * 0.94)
    f = font(kind, size); bb = f.getbbox(s)
    depth = max(3, size // 18); pad = size // 3 + depth
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    pos = (pad - bb[0], pad - bb[1])
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).text(pos, s, font=f, fill=255)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    # bong mem duoi chan
    sh = Image.new('RGBA', (w, h), (20, 70, 60, 0)); sh.putalpha(m.point(lambda v: v * 70 // 255))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(size // 10)), (depth, depth * 2))
    c = np.float32(col)
    dark = tuple(int(v) for v in c * 0.55)
    for i in range(depth, 0, -1):  # khoi noi
        lay = Image.new('RGBA', (w, h), dark + (0,)); lay.putalpha(m)
        out.alpha_composite(lay, (i, i))
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top = np.clip(c * 1.25 + 30, 0, 255); bot = c * 0.82
    g = (top * (1 - yy) + bot * yy) * np.ones((1, w, 1), np.float32)
    face = np.dstack([g, np.asarray(m, np.float32)[..., None]]).astype(np.uint8)
    out.alpha_composite(Image.fromarray(face, 'RGBA'))
    return _italic(out)


def _small_word(s, size, col):
    f = font('uim', size); bb = f.getbbox(s); pad = size // 3
    im = Image.new('RGBA', (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), s, font=f, fill=tuple(col) + (255,))
    return _italic(im, 0.2)


def _paper(W, H):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = ((xx / W - 0.5) / 0.8) ** 2 + ((yy / H - 0.38) / 0.6) ** 2
    base = np.float32([0.965, 0.968, 0.972]) - np.clip(d, 0, 1)[..., None] * np.float32([0.10, 0.095, 0.085])
    rng = np.random.default_rng(3)
    return np.clip(base + rng.normal(0, 0.006, (H, W, 1)).astype(np.float32), 0, 1)


def _noise(h, w, seed, cell):
    """Nhieu khoi vuong nho (hat bui) de lam mat na hien/tan."""
    rng = np.random.default_rng(seed)
    n = rng.random((max(1, h // cell), max(1, w // cell))).astype(np.float32)
    return cv2.resize(n, (w, h), interpolation=cv2.INTER_NEAREST)


def _reveal(im, p, seed, out=False):
    """p 0->1: chu hien tu hat (in) hoac tan thanh hat (out). Tra ve anh RGBA da nhan mat na."""
    a = np.asarray(im, np.float32).copy(); h, w = a.shape[:2]
    cell = max(3, h // 40)
    n = _noise(h, w, seed, cell)
    xr = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    th = n * 0.6 + xr * 0.4  # quet nhe tu trai sang
    if out: m = np.clip((th - p * 1.25 + 0.1) / 0.12, 0, 1)
    else: m = np.clip((p * 1.25 - th) / 0.12, 0, 1)
    a[..., 3] *= m
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def _specks(c, cx, cy, ww, hh, p, seed, col, alpha):
    """Hat bui xanh bay ra quanh chu luc hien/tan."""
    rng = np.random.default_rng(seed); n = 46
    xs = rng.uniform(-0.55, 0.55, n) * ww; ys = rng.uniform(-0.5, 0.5, n) * hh
    vx = rng.normal(0, 0.12, n) * ww; vy = -rng.uniform(0.05, 0.3, n) * hh
    sz = rng.integers(3, 9, n)
    lay = np.zeros((c.H, c.W, 4), np.float32)
    for i in range(n):
        x = int(cx + xs[i] + vx[i] * p); y = int(cy + ys[i] + vy[i] * p); s = int(sz[i] * c.W / 1080)
        if 0 <= x < c.W - s and 0 <= y < c.H - s:
            lay[y:y + s, x:x + s, :3] = np.float32(col) / 255; lay[y:y + s, x:x + s, 3] = 1
    a = lay[..., 3:4] * alpha * math.sin(math.pi * clamp(p)) * (1 - c.m[..., None])
    c.img = c.img * (1 - a) + lay[..., :3] * a


@effect('paper-word', 'the room fades to bright paper, a small italic lead-in and one huge teal 3D word appear behind your head out of dust, phrase by phrase as you talk')
def fx_paper_word(c, e):
    W, H = c.W, c.H
    k = fx.ramp(c, e, 0.25, 0.25)
    col = rgb(e.o.get('color'), TEAL)
    # 1) nen: phong mo, loang ve giay sang; giu nguoi
    paper = cached(e, 'paper', lambda: _paper(W, H))
    room = cv2.GaussianBlur(c.img, (0, 0), W * 0.02)
    ghost = float(e.o.get('ghost', 0.12))  # chut phong cu con lo (ghe, ban) cho khoi phang
    bg = paper * (1 - ghost) + (paper * 0.6 + room * 0.4) * ghost
    mk = np.clip((c.m - 0.45) / 0.3, 0, 1)
    mk = cv2.GaussianBlur(mk, (0, 0), 1.5); m = mk[..., None]
    c.img = c.img * m + (c.img * (1 - k) + bg * k) * (1 - m)
    # 2) cac cum chu
    groups = [g for g in str(e.o.get('text', 'mình làm|VIDEO')).split(';') if g.strip()]
    if e.o.get('at'): ts = [float(x) - e.start for x in str(e.o['at']).split(';')]
    else: ts = [e.d * i / len(groups) for i in range(len(groups))]
    ts = (ts + [e.d * i / len(groups) for i in range(len(groups))])[:len(groups)]
    idx = max([i for i, t in enumerate(ts) if c.lt >= t] or [0])
    t0 = ts[idx]; t1 = ts[idx + 1] if idx + 1 < len(ts) else e.d
    parts = groups[idx].split('|')
    small, big = (parts[0].strip(), parts[1].strip()) if len(parts) > 1 else ('', parts[0].strip())
    bi = cached(e, ('b', idx), lambda: _big_word(big.upper(), W * 0.86, int(W * 0.26), col))
    si = cached(e, ('s', idx), lambda: _small_word(small, int(W * 0.04), col)) if small else None
    # vi tri: tam chu ngang tran -> dau che giua chu (dung kieu mau), chi tinh 1 lan cho ca hieu ung
    def spot():
        # bat dau ngang tran (dau che giua chu nhu mau); chu ngan bi che qua nhieu thi nhich dan len
        ht = head_top(c); a = np.asarray(bi.split()[3], np.float32) / 255
        hh, ww = a.shape; x0 = int(W / 2 - ww / 2); need = float(e.o.get('show', 0.62))
        lo = H * fx.SAFE['hard_top'] + hh * 0.42
        best = None
        for f in np.linspace(float(e.o.get('y', 0.25)), -1.2, 20):
            cy = clamp(ht + (c.fy - ht) * f, lo, H * 0.6); y0 = int(cy - hh / 2)
            ys, xs = slice(max(0, y0), min(H, y0 + hh)), slice(max(0, x0), min(W, x0 + ww))
            aa = a[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
            vis = float((aa * (1 - c.m[ys, xs])).sum() / max(1.0, a.sum()))
            if best is None or vis > best[0]: best = (vis, cy)
            if vis >= need: return cy
        return best[1]
    cy = cached(e, ('cy', idx), spot); cx = W / 2
    lt = c.lt - t0; dur = t1 - t0
    pin = clamp(lt / 0.32); pout = clamp((lt - (dur - 0.22)) / 0.22) if idx + 1 < len(ts) else clamp((c.lt - (e.d - 0.25)) / 0.25)
    al = k
    if pout > 0: im = _reveal(bi, pout, idx * 7 + 1, out=True)
    elif pin < 1: im = _reveal(bi, ease_out(pin), idx * 7 + 1)
    else: im = bi
    sc = 1.06 - 0.06 * ease_out(pin)
    fx.place(c, im, cx, cy, sc, 0, al, behind=True)
    if pin < 1: _specks(c, cx, cy, bi.width, bi.height, pin, idx * 7 + 2, col, al * 0.8)
    if pout > 0: _specks(c, cx, cy, bi.width, bi.height, pout, idx * 7 + 3, col, al * 0.8)
    if si is not None:
        q = ease_out(clamp((lt - 0.0) / 0.25)) * (1 - pout)
        sx = cx - bi.width / 2 + si.width / 2 + bi.width * 0.08
        fx.place(c, si, sx, cy - bi.height * 0.36 + (1 - q) * W * 0.015, 1, 0, q * al, behind=True)


if __name__ == '__main__':
    fx.main()
