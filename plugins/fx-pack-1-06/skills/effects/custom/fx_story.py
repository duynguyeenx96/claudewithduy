#!/usr/bin/env python3
"""5 hieu ung kieu "reel tu gioi thieu" (Claude with Duy, 2026-12-04). Chi hoc y tu mot reel quang cao app,
khong chep mau, font, hinh cua ho.

sticker-name  giay mau cat dan bay vao sau lung, chu to phat sang nam SAU dau + dong chu viet tay
              text = 'chu viet tay|CHU TO'; script=below de dong viet tay nam duoi (kieu cau chot)
script-line   dong chu viet tay vang neon tu viet ra ngang nguc, vai manh giay o mep khung
              text = cum ngan; stickers=0 de tat giay
type-caption  phu de chu hep trang go tung chu khop loi, 1-2 dong o nguc
              text = ca cau; at = giay video luc moi TU bat dau (';'), thieu thi go deu
star-list     2-3 dong co dau * dau dong, noi ve nao go ve do
              text = 've 1|ve 2'; at = giay video luc moi ve bat dau (';')
echo-wall     nen thanh tuong chu lap nhieu dong, cac dong truot nguoc chieu, dau che chu; giat zoom vao
              text = 1 tu; color = mau chu (mac dinh tim); zoom = 1.25 (1 = khong zoom)

Nap tu fx_vi.py. Chay rieng:
  python custom/fx_vi.py echo-wall in.mp4 out.mp4 --start 6 --end 8 --text "REELS"
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts'))
import fx  # noqa: E402
from fx import effect, clamp, ease_out, ease_back, ease_inout, font, cached, place, comp, to_np, word_spot, face_cam, rgb, SAFE  # noqa: E402
import numpy as np  # noqa: E402
import cv2  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

fx.FONT['vnb'] = os.path.join(fx.ROOT, 'fonts', 'BeVietnamPro-Black.ttf')
fx.FONT['cond'] = os.path.join(fx.ROOT, 'fonts', 'Anton-Regular.ttf')
fx.FONT['script'] = os.path.join(fx.ROOT, 'fonts', 'DancingScript.ttf')
fx.WGHT['script'] = (700,)
fx.ALIASES.update({'sticker': 'sticker-name', 'collage-name': 'sticker-name', 'script': 'script-line', 'neon-script': 'script-line',
                   'type': 'type-caption', 'typewriter': 'type-caption', 'stars': 'star-list', 'echo': 'echo-wall', 'word-wall': 'echo-wall'})

NEON = (236, 255, 84)      # vang chanh cua chu viet tay
PAPERS = [(150, 214, 60), (238, 92, 150), (255, 212, 64), (66, 140, 236), (244, 120, 70)]
VIOLET = (178, 92, 255)


def _fade(c, e, t=0.2): return clamp((e.d - c.lt) / t)


def _at(e, n):
    """Moc giay (tinh tu dau hieu ung) cho n muc tu option at (giay video, ';'). Thieu thi None."""
    a = e.o.get('at')
    if a is None or str(a).strip() == '': return None
    v = [float(x) - e.start for x in str(a).replace(',', ';').split(';') if x.strip()]
    return v[:n] + [v[-1] + 0.25 * (k + 1) for k in range(n - len(v))] if v else None


# ---------- giay mau ----------
def _grain(im, amt=6, seed=0):
    """Van giay: hat nhieu + vet xo nhe, de manh giay khong phang nhu vector."""
    a = np.asarray(im).astype(np.float32); h, w = a.shape[:2]; r = np.random.default_rng(seed)
    n = r.normal(0, amt, (h, w, 1)); fib = cv2.GaussianBlur(r.normal(0, amt * 2.2, (h, w)).astype(np.float32), (0, 0), sigmaX=6, sigmaY=0.6)[..., None]
    a[..., :3] = np.clip(a[..., :3] + n + fib * 0.5, 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def _rough(pts, s, r):
    """Mep giay cat tay: chia nho canh, dich nhe tung diem."""
    out = []
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / (s * 0.08)))
        for k in range(n):
            u = k / n; out.append((x0 + (x1 - x0) * u + r.normal(0, s * 0.006), y0 + (y1 - y0) * u + r.normal(0, s * 0.006)))
    return out


def _paper(kind, s, col, seed):
    """Mot manh giay RGBA canh ~s px: burst (tia nang), grid (giay ke o), star (sao nhon), strip (bang giay)."""
    r = np.random.default_rng(seed); pad = int(s * 0.12)
    im = Image.new('RGBA', (s + 2 * pad, s + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im); C = tuple(col) + (255,)
    cx = cy = s / 2 + pad
    if kind == 'burst':  # tia giay roi nhau, xoe quat ~140 do tu mot goc
        n = 8
        for k in range(n):
            a0 = math.radians(-160 + k * 140 / (n - 1) + r.normal(0, 3)); L = s * r.uniform(0.36, 0.5); r0 = s * 0.08
            b, t = s * 0.016, s * r.uniform(0.04, 0.055); ux, uy = math.cos(a0), math.sin(a0); px, py = -uy, ux
            bx, by = cx + ux * r0, cy + s * 0.2 + uy * r0; tx, ty = cx + ux * L, cy + s * 0.2 + uy * L
            pts = [(bx + px * b, by + py * b), (tx + px * t, ty + py * t), (tx - px * t, ty - py * t), (bx - px * b, by - py * b)]
            d.polygon(_rough(pts, s, r), fill=C)
    elif kind == 'star':
        n = 7; pts = []
        for k in range(2 * n):
            rr = s * (0.48 if k % 2 == 0 else 0.2) * r.uniform(0.85, 1.1); a0 = k * math.pi / n
            pts.append((cx + math.cos(a0) * rr, cy + math.sin(a0) * rr))
        d.polygon(_rough(pts, s, r), fill=C)
    else:
        wq, hq = (s * 0.9, s * 0.62) if kind == 'grid' else (s, s * 0.22)
        pts = [(cx - wq / 2, cy - hq / 2), (cx + wq / 2, cy - hq / 2 + r.normal(0, s * 0.02)), (cx + wq / 2, cy + hq / 2), (cx - wq / 2, cy + hq / 2)]
        d.polygon(_rough(pts, s, r), fill=C)
        if kind == 'grid':
            m = Image.new('L', im.size, 0); ImageDraw.Draw(m).polygon(_rough(pts, s, r), fill=255)
            g = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g); st = s * 0.09; lw = max(1, s // 160)
            x = cx - wq / 2
            while x < cx + wq / 2: gd.line([(x, 0), (x, im.height)], fill=(255, 255, 255, 120), width=lw); x += st
            y = cy - hq / 2
            while y < cy + hq / 2: gd.line([(0, y), (im.width, y)], fill=(255, 255, 255, 120), width=lw); y += st
            g.putalpha(Image.fromarray(np.minimum(np.asarray(g)[..., 3], np.asarray(m))))
            im.alpha_composite(g)
    return fx.shadowed(_grain(im, seed=seed), blur=max(4, s // 40), dy=max(3, s // 60), alpha=110)


# bo cuc: (loai, mau, x, y theo khung, co theo W, goc) - x,y la tam; nam o 4 goc quanh dau, khong vao mat
LAYOUTS = {
    'name': [('burst', 0, 0.12, 0.17, 0.42, 15), ('grid', 1, 0.88, 0.24, 0.40, -18), ('star', 2, 0.10, 0.52, 0.36, 8),
             ('grid', 3, 0.92, 0.55, 0.30, 24), ('strip', 4, 0.22, 0.36, 0.30, -32)],
    'line': [('burst', 1, 0.10, 0.28, 0.34, 70), ('grid', 3, 0.94, 0.40, 0.30, 12), ('star', 2, 0.08, 0.62, 0.26, -10)],
}


def collage(c, e, which, k_in, al):
    """Ve giay mau sau lung nguoi. k_in: tien do bay vao (0..1, tung manh tre nhau)."""
    lay = LAYOUTS[which]
    for j, (kind, ci, x, y, sz, rot) in enumerate(lay):
        k = ease_back(clamp((k_in - j * 0.09) / 0.45))
        if k <= 0: continue
        im = cached(e, ('pp', which, j), lambda kind=kind, ci=ci, sz=sz, j=j: _paper(kind, int(c.W * sz), PAPERS[ci], 11 + j * 7))
        wob = math.sin(c.lt * 1.3 + j) * 2.0
        sx = 1 if x > 0.5 else -1
        place(c, im, c.W * (x + sx * (1 - k) * 0.25), c.H * y, 0.6 + 0.4 * k, rot + wob + (1 - k) * 40 * sx, al * clamp(k * 2), behind=True)


# ---------- chu ----------
def glow_word(s, size, kind, fill=(255, 255, 255), glow=(255, 255, 255), gblur=None, italic=0.0):
    """Chu phat sang vua phai: mot lop sang mo rong + lop sang sat chu, khong loe trang ca vung."""
    f = font(kind, size); bb = f.getbbox(s); gb = gblur or max(4, size // 9); pad = gb * 3 + size // 6
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad; pos = (pad - bb[0], pad - bb[1])
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).text(pos, s, font=f, fill=255)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for blur, a in ((gb * 2.2, 0.55), (gb * 0.7, 0.8)):
        g = Image.new('RGBA', (w, h), tuple(glow) + (0,)); g.putalpha(m.filter(ImageFilter.GaussianBlur(blur)).point(lambda v, a=a: int(v * a)))
        out.alpha_composite(g)
    face = Image.new('RGBA', (w, h), tuple(fill) + (0,)); face.putalpha(m); out.alpha_composite(face)
    if italic:
        dx = int(italic * h); out = out.transform((w + dx, h), Image.AFFINE, (1, italic, -dx, 0, 1, 0), Image.BICUBIC)
    return out


def fit_size(s, kind, max_w, start):
    size = int(start)
    while size > 12 and font(kind, size).getlength(s) > max_w: size = int(size * 0.94)
    return size


def write_on(im, p):
    """Lo dan chu tu trai sang phai nhu dang viet, mep lo mem."""
    if p >= 1: return im
    w = im.width; x = int(w * p); feather = max(4, w // 30)
    a = np.asarray(im).copy(); ramp_ = np.clip((x - np.arange(w)) / feather, 0, 1).astype(np.float32)
    a[..., 3] = (a[..., 3] * ramp_[None, :]).astype(np.uint8)
    return Image.fromarray(a, 'RGBA')


def chest_y(c, h):
    """Tam y cho khoi chu o nguc: duoi cam, khong xuong dai phu de/nut cua dien thoai.
    Quay can (mat rong > 28% khung): 1.55 mat la tut xuong mic/dai phu de, nen sat cam hon."""
    y = c.fy + c.fw * (1.55 if c.fw < c.W * 0.28 else 1.1) + h / 2
    return clamp(y, c.H * 0.5, c.H * SAFE['bottom'] - h / 2)


def chest_place(c, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    """Chu o nguc: chi ne mat khi khoi chu cham len tren cam. Vung ne mat cua fx.comp cao toi 1.6 mat,
    quay can thi no an ca nguc va cuc mic, chu bi khoet lo o giua."""
    bb = im.getchannel("A").point(lambda v: 255 if v > 90 else 0).getbbox() or (0, 0, 0, im.height)
    top = cy + (bb[1] - im.height / 2) * scale  # mep tren cua net chu, bo quang sang
    place(c, im, cx, cy, scale, rot, alpha, guard=top < c.fy + c.fw * 0.6)  # cam that o khoang fy + 0.55 mat (hop mat YuNet)


# ---------- hieu ung ----------
@effect('sticker-name', 'cut-paper shapes fly in behind you, a big glowing word sits behind your head with a handwritten line')
def fx_sticker_name(c, e):
    raw = str(e.o.get('text', 'mình là|DUY')); small, big = raw.split('|', 1) if '|' in raw else ('', raw)
    big = big.strip().upper(); small = small.strip(); al = _fade(c, e)
    collage(c, e, 'name', c.lt / 0.7, al)
    S = fit_size(big, 'cond', c.W * 0.78, c.H * 0.13)
    bw = cached(e, 'big', lambda: glow_word(big, S, 'cond', glow=(255, 236, 250), gblur=max(5, S // 11)))
    k = ease_back(clamp((c.lt - 0.12) / 0.35))
    y, sc, bh = word_spot(c, bw.height, e, tuck=0.32)
    if bh and y > c.fy: bh = False  # 'sau dau' ma rot xuong duoi mat = sau ao, khong doc duoc
    if not bh: y = chest_y(c, bw.height * sc)  # quay can: tren dau het cho, dat len nguc tren mic
    (place(c, bw, c.W / 2, y, sc * (0.7 + 0.3 * k), 0, al * clamp(k * 2), behind=True) if bh else
     chest_place(c, bw, c.W / 2, y, sc * (0.7 + 0.3 * k), 0, al * clamp(k * 2)))
    if small:
        ss = fit_size(small, 'script', c.W * 0.6, S * 0.42)
        sw = cached(e, 'small', lambda: glow_word(small, ss, 'script', fill=NEON, glow=NEON, gblur=max(3, ss // 7)))
        p = ease_inout(clamp((c.lt - 0.3) / 0.55))
        if e.o.get('script') == 'below':
            sy = chest_y(c, sw.height); chest_place(c, write_on(sw, p), c.W / 2, sy, 1, 4, al)
        elif not bh:  # chu to dang o nguc: dong viet tay sat tren net chu to
            bb = bw.getchannel('A').point(lambda v: 255 if v > 90 else 0).getbbox()
            sy = y + (bb[1] - bw.height / 2) * sc - ss * 0.35
            chest_place(c, write_on(sw, p), c.W / 2, sy, sc, 4, al)
        else:
            sy = y - bw.height * sc * 0.36
            place(c, write_on(sw, p), c.W / 2 - bw.width * sc * 0.08, sy, sc, 6, al, behind=False, guard=True)


@effect('script-line', 'a neon-yellow handwritten line writes itself across your chest, with paper shapes at the edges')
def fx_script_line(c, e):
    s = str(e.o.get('text', 'làm video về Claude')); al = _fade(c, e)
    if str(e.o.get('stickers', '1')) not in ('0', 'false', 'no'): collage(c, e, 'line', c.lt / 0.6, al)
    ss = fit_size(s, 'script', c.W * 0.84, c.W * 0.13)
    im = cached(e, 'line', lambda: glow_word(s, ss, 'script', fill=NEON, glow=NEON, gblur=max(3, ss // 7)))
    p = ease_inout(clamp((c.lt - 0.08) / max(0.5, min(1.1, e.d * 0.45))))
    chest_place(c, write_on(im, p), c.W / 2, chest_y(c, im.height), 1, 5, al)


def _type_layout(c, lines, kind, size):
    imgs = [glow_word(l, size, kind, gblur=max(3, size // 10)) for l in lines]
    return imgs


def _wrap(words, kind, size, max_w):
    lines, cur = [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if cur and font(kind, size).getlength(t) > max_w: lines.append(cur); cur = w
        else: cur = t
    return lines + ([cur] if cur else [])


@effect('type-caption', 'a tall white caption types itself across your chest letter by letter, in time with your words')
def fx_type_caption(c, e):
    s = str(e.o.get('text', 'bí quyết của mình là')).upper(); words = s.split(); al = _fade(c, e)
    def lay():
        size = int(c.W * 0.085)
        while True:
            ls = _wrap(words, 'cond', size, c.W * 0.78)
            if len(ls) <= 2 or size < c.W * 0.05: return size, ls
            size = int(size * 0.92)
    size, ls = cached(e, 'lay', lay)
    at = _at(e, len(words))
    n_chars = len(' '.join(words))
    if at:  # chu thu j cua tu i hien trong khoang [at_i, at_i+0.22]
        shown = 0; pos = 0
        for i, w in enumerate(words):
            f = clamp((c.lt - at[i]) / max(0.12, min(0.3, (at[i + 1] - at[i]) if i + 1 < len(at) else 0.25)))
            shown = pos + f * len(w) if f > 0 else shown; pos += len(w) + 1
    else:
        shown = n_chars * clamp(c.lt / max(0.4, e.d * 0.7))
    lh = size * 1.12; y0 = chest_y(c, lh * len(ls)) - lh * (len(ls) - 1) / 2; pos = 0
    for li, line in enumerate(ls):
        k = int(clamp(shown - pos, 0, len(line)))
        if k > 0:
            im = cached(e, ('t', li, k), lambda line=line, k=k: glow_word(line[:k], size, 'cond', gblur=max(3, size // 10)))
            full_w = cached(e, ('w', li), lambda line=line: font('cond', size).getlength(line))
            x = c.W / 2 - full_w / 2 + im.width / 2 - (im.width - font('cond', size).getlength(line[:k])) / 2
            chest_place(c, im, x, y0 + li * lh, 1, 0, al)
        pos += len(line) + 1


@effect('star-list', 'two or three short lines, each with a * bullet, type in one by one as you say them')
def fx_star_list(c, e):
    items = [x.strip().upper() for x in str(e.o.get('text', 'không cần biết dựng|không cần kéo timeline')).split('|') if x.strip()]
    al = _fade(c, e); at = _at(e, len(items)) or [j * e.d * 0.8 / len(items) for j in range(len(items))]
    size = cached(e, 'sz', lambda: min(fit_size('* ' + it, 'cond', c.W * 0.8, c.W * 0.075) for it in items))
    lh = size * 1.15; block = lh * len(items); y0 = chest_y(c, block) - block / 2 + lh / 2
    widest = max(font('cond', size).getlength('* ' + it) for it in items); x0 = c.W / 2 - widest / 2
    for j, it in enumerate(items):
        line = '* ' + it; dur = max(0.3, min(0.7, len(it) * 0.035))
        k = int(len(line) * clamp((c.lt - at[j]) / dur))
        if k <= 0: continue
        im = cached(e, ('s', j, k), lambda line=line, k=k: glow_word(line[:k], size, 'cond', gblur=max(3, size // 10)))
        tw = font('cond', size).getlength(line[:k]); pad = (im.width - tw) / 2
        chest_place(c, im, x0 + tw / 2 + 0 * pad, y0 + j * lh, 1, 0, al)


@effect('echo-wall', 'the wall behind you turns into one word repeated row after row, rows sliding opposite ways, with a punch-in')
def fx_echo_wall(c, e):
    z = float(e.o.get('zoom', 1.25)); al = _fade(c, e); k = ease_out(c.lt / 0.25)
    if z > 1.001: face_cam(c, 1 + (z - 1) * ease_out(c.lt / 0.2), 0.5)
    word = str(e.o.get('text', 'REELS')).upper(); col = rgb(e.o.get('color'), VIOLET)
    rows = int(e.o.get('rows', 6))
    rh = c.H * 0.62 / rows; size = int(rh * 0.98)
    def strip():
        w1 = glow_word(word, size, 'vnb', fill=tuple(int(min(255, v * 0.35 + 190)) for v in col), glow=col, gblur=max(4, size // 8), italic=0.14)
        n = int(c.W * 2.4 / max(1, w1.width * 0.8)) + 2; gap = -int(w1.width * 0.24)
        out = Image.new('RGBA', (n * (w1.width + gap), w1.height), (0, 0, 0, 0))
        for i in range(n): out.alpha_composite(w1, (i * (w1.width + gap), 0))
        return to_np(out), w1.width + gap
    S, unit = cached(e, 'strip', strip)
    # nen: lam toi + nhuom mau chu (chi phan nen, nguoi giu nguyen)
    bgm = (1 - c.m)[..., None] * al * k
    tint = np.float32(col) / 255 * 0.35
    c.img = c.img * (1 - bgm * 0.72) + (c.img * 0.25 + tint) * bgm * 0.72
    top = c.H * 0.06
    for r in range(rows):
        sp = c.W * 0.12 * (1 if r % 2 == 0 else -1)
        off = ((c.lt * sp + r * unit * 0.37) % unit) - unit
        y = top + r * rh - (S.shape[0] - rh) / 2
        comp(c, S, off, y, al * k * (1 - 0.08 * r), behind=True)
