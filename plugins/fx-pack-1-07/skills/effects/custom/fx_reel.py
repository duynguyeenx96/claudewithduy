#!/usr/bin/env python3
"""6 hieu ung them, dung lai tu 2 reel "Raw vs Final" (Claude with Duy, 2026-11-25).

  brand-card      : khung hinh thu lai thanh the bo goc tren nen vang, dau ban troi ra khoi mep the,
                    chu ma to phia sau (dong 1) va phia truoc (dong 2), the nhan vang bat ra o 2 goc
  guide-word      : nen thanh den trang (ban giu mau), chu vang nghieng truot vao sau co, duong ke dut nhu luoi can le
  light-leak      : chuyen canh anh sang tim hong loa ra, mot vet sang trang xoay qua
  highlight-pill  : vien chu vang nghieng tren nguc, dong phu hien tung tu, vach sang trang luot ngang sau dau
  question-frame  : khung neon do sau dau, 2 bong "?" bat ra, chu vang phat sang tren nguc + dong phu trong vien trang
  serif-stack     : chu xep tang tren dau: chu nho, mot tu serif nghieng that to (lo dan tu trai), chu nho canh phai

Nap tu fx_vi.py (chu co dau tieng Viet). Chay rieng:
  python custom/fx_vi.py question-frame in.mp4 out.mp4 --start 2 --end 4.5 --text "TẠI SAO" --opt sub="vì sao không ai xem?"
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts'))
import fx  # noqa: E402
from fx import (effect, clamp, ease_out, ease_back, ease_inout, text_img, fit_text, font, comp, place,  # noqa: E402
                cached, rrect, shadowed, rgb, fade, pop, to_np, grade, word_spot, head_top)
import numpy as np  # noqa: E402
import cv2  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

fx.FONT['vnb'] = os.path.join(fx.ROOT, 'fonts', 'BeVietnamPro-Black.ttf')  # dam, du dau tieng Viet
fx.ALIASES.update({'brand': 'brand-card', 'guides': 'guide-word', 'leak': 'light-leak', 'pill': 'highlight-pill',
                   'question': 'question-frame', 'serif': 'serif-stack'})
GOLD = (255, 214, 10)
DARK = (24, 20, 14)


def italic(im, k=0.18):
    """Nghieng chu sang phai (phong khong co ban italic)."""
    w, h = im.size; dx = int(k * h)
    return im.transform((w + dx, h), Image.AFFINE, (1, k, -dx, 0, 1, 0), Image.BICUBIC)


def ital_text(s, max_w, start, fill, **kw):
    return italic(fit_text(s, max_w, 'vnb', start, fill=fill, **kw))


def lerp(a, b, t): return a + (b - a) * t


def round_mask(W, H, x0, y0, x1, y1, r):
    m = np.zeros((H, W), np.uint8); x0, y0, x1, y1, r = int(x0), int(y0), int(x1), int(y1), int(max(0, r))
    r = min(r, (x1 - x0) // 2, (y1 - y0) // 2)
    cv2.rectangle(m, (x0 + r, y0), (x1 - r, y1), 255, -1); cv2.rectangle(m, (x0, y0 + r), (x1, y1 - r), 255, -1)
    if r > 0:
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)): cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return cv2.GaussianBlur(m, (0, 0), 1.0).astype(np.float32) / 255.0


def pill(text, size, fill=(250, 205, 30), ink=(40, 30, 0), kind='uib', grad=None, slant=False):
    t = text_img(text, size, kind, ink)
    if slant: t = italic(t)
    w, h = int(t.width + size * 0.5), int(t.height * 0.78)
    im = rrect(w, h, h // 2, fill + (255,))
    if grad:  # do doc tu mau tren xuong mau duoi
        a = np.asarray(im, np.float32); yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        a[..., :3] = np.float32(grad[0]) * (1 - yy) + np.float32(grad[1]) * yy
        im = Image.fromarray(a.astype(np.uint8))
        ImageDraw.Draw(im).rounded_rectangle([3, 2, w - 4, h * 0.45], h // 3, fill=(255, 255, 255, 60))
    im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
    return shadowed(im, max(4, size // 6), max(2, size // 12), 110)


# ---------------------------------------------------------------- brand-card
def _yellow_bg(W, H):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    hl = np.exp(-(((xx / W - 0.38) / 0.5) ** 2 + ((yy / H - 0.45) / 0.27) ** 2))[..., None]
    return np.float32([0.98, 0.83, 0.16]) * (1 - hl) + np.float32([1.0, 0.985, 0.93]) * hl


@effect('brand-card', 'your shot shrinks into a rounded card on a sunny yellow page, your head pops out over the top, giant ghost words behind and in front, yellow tags pop at the corners')
def fx_brand_card(c, e):
    W, H = c.W, c.H
    p = ease_out(c.lt / 0.4) * (1 - ease_inout((c.lt - (e.d - 0.25)) / 0.25))
    if p <= 0.001: return
    words = str(e.o.get('text', 'BRAND|Business')).split('|')
    tags = [t for t in str(e.o.get('tags', '')).split('|') if t.strip()]
    bg = cached(e, 'bg', lambda: _yellow_bg(W, H))
    ww, wh = W * 0.66, H * 0.36; cx, cy = W / 2, H * 0.49
    sf = float(e.o.get('scale', 0.74))
    def anchor():
        ht = head_top(c); ay = ht + (wh / 2) / sf + c.fw * 0.55  # mep tren the cat ngang tran -> dau troi ra ngoai
        ax = clamp(c.fx, (ww / 2) / sf, W - (ww / 2) / sf)
        return ax, clamp(ay, (wh / 2) / sf, H - (wh / 2) / sf)
    ax, ay = cached(e, 'anc', anchor)
    s = lerp(1.0, sf, p); A = (lerp(W / 2, ax, p), lerp(H / 2, ay, p)); C = (lerp(W / 2, cx, p), lerp(H / 2, cy, p))
    M = np.float32([[s, 0, C[0] - s * A[0]], [0, s, C[1] - s * A[1]]])
    src = cv2.warpAffine(c.img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    sm = cv2.warpAffine(c.m, M, (W, H), flags=cv2.INTER_LINEAR)
    w_, h_ = lerp(W, ww, p), lerp(H, wh, p); x0, y0 = C[0] - w_ / 2, C[1] - h_ / 2
    win = round_mask(W, H, x0, y0, x0 + w_, y0 + h_, W * 0.06 * p)
    c.img = bg.copy()
    k = clamp((p - 0.5) / 0.5)
    if words and words[0]:  # chu ma phia sau the
        g1 = cached(e, 'g1', lambda: fit_text(words[0], W * 0.86, 'vnb', int(W * 0.26), fill=(255, 236, 120), glow=((255, 255, 240), 14)))
        place(c, g1, W / 2, y0 - g1.height * 0.12, 1, 0, 0.9 * k)
    sh = cv2.GaussianBlur(np.roll(win, int(W * 0.02), 0), (0, 0), W * 0.03)[..., None]
    c.img *= 1 - 0.3 * sh * p
    wn = win[..., None]; c.img = c.img * (1 - wn) + src * wn
    yy = np.arange(H, dtype=np.float32)[:, None]
    popm = (sm * (1 - win) * (yy < y0 + h_ * 0.5))[..., None]
    c.img = c.img * (1 - popm) + src * popm
    c.m = sm * np.clip(win + popm[..., 0], 0, 1)
    c.fx, c.fy, c.fw = C[0] + s * (c.fx - A[0]), C[1] + s * (c.fy - A[1]), c.fw * s
    if len(words) > 1 and words[1]:  # chu ma phia truoc, mo
        g2 = cached(e, 'g2', lambda: fit_text(words[1], W * 0.8, 'vnb', int(W * 0.2), fill=(255, 255, 255), shadow=12))
        place(c, g2, W / 2, y0 + h_ * 0.96, 1, 0, 0.55 * k)
    for i, t in enumerate(tags[:2]):
        q = pop(c, 0.45 + 0.25 * i, 0.3)
        if q <= 0: continue
        im = cached(e, ('tag', i), lambda: pill(t, int(W * 0.032)))
        tx = x0 + w_ - im.width * 0.28 if i == 0 else x0 + im.width * 0.3
        ty = y0 + h_ * (0.27 if i == 0 else 0.8)
        place(c, im, tx, ty, q, 0, clamp(q * 2) * k)
        dot = cached(e, 'dot', lambda: shadowed(_dot(int(W * 0.018)), 3, 2, 90))
        place(c, dot, tx + (-im.width * 0.38 if i == 0 else im.width * 0.4), ty + im.height * 0.42, q, 0, clamp(q * 2) * k)


def _dot(d):
    im = Image.new('RGBA', (d, d), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([0, 0, d - 1, d - 1], fill=(255, 214, 10, 255), outline=(255, 255, 255, 255), width=max(2, d // 6))
    return im


# ---------------------------------------------------------------- guide-word
def _dashes(d, a, b, horiz, dash, gap, fill, width):
    pos = a
    while pos < b:
        e_ = min(b, pos + dash)
        d.line([(pos, horiz[1]), (e_, horiz[1])] if horiz[0] else [(horiz[1], pos), (horiz[1], e_)], fill=fill, width=width)
        pos += dash + gap


@effect('guide-word', 'the room drains to black and white while you keep your colour, a slanted yellow word slides in behind your neck, framed by dashed guide lines')
def fx_guide_word(c, e):
    W, H = c.W, c.H; k = fx.ramp(c, e, 0.25, 0.2); al = fade(c, e)
    m = c.m[..., None]
    bw = grade(c.img, 'bw') * np.float32([0.8, 0.76, 0.73])
    c.img = c.img * m + (c.img * (1 - k) + bw * k) * (1 - m)
    col = rgb(e.o.get('color'), GOLD)
    wi = cached(e, 'w', lambda: ital_text(str(e.o.get('text', 'MARKETING')), W * 0.6, int(W * 0.12), col, shadow=8))
    def geo():  # chon do cao ma chu lo ra nhieu nhat (vai, ghe khong che), tu cam xuong co, roi len ngang mat
        cx = min(c.fx - c.fw * 0.45 + wi.width / 2, W * 0.95 - wi.width / 2)
        x0, x1, th = int(max(0, cx - wi.width * 0.45)), int(min(W, cx + wi.width * 0.45)), int(wi.height * 0.3)
        best = None
        for f in np.linspace(1.0, -0.1, 12):
            cy = clamp(c.fy + c.fw * f, H * 0.2, H * 0.72)
            vis = 1 - float(c.m[int(cy - th):int(cy + th), x0:x1].mean())
            if best is None or vis > best[0] + 0.08: best = (vis, cy)
        if e.o.get('y') is not None:  # khung ngồi sát, vai che hết hai bên: cho đặt tay độ cao (0-1), chữ giữa khung
            return W * 0.5, float(e.o['y']) * H
        return cx, best[1]
    cx, cy = cached(e, 'geo', geo)
    q = ease_out((c.lt - 0.1) / 0.35)
    place(c, wi, cx + (1 - q) * W * 0.5, cy, 1, 0, clamp(q * 1.5) * al, behind=True)
    lp = ease_out(c.lt / 0.5)
    if lp <= 0: return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    th = wi.height * 0.36; fill = (255, 255, 255, 215); lw = max(2, W // 400); dash, gap = W * 0.016, W * 0.011
    for y in (cy - th, cy + th):
        _dashes(d, W * (1 - lp), W, (True, y), dash, gap, fill, lw)
    xr = cx + wi.width * 0.47
    for x in (xr, W * 0.06):
        _dashes(d, 0, H * lp, (False, x), dash, gap, fill, lw)
    comp(c, to_np(lay), 0, 0, al * 0.9, behind=True)


# ---------------------------------------------------------------- light-leak
@effect('light-leak', 'a purple and pink light leak washes over the frame with a white swirl of light, a soft transition between two ideas')
def fx_light_leak(c, e):
    W, H = c.W, c.H; p = clamp(c.lt / e.d); I = math.sin(math.pi * p) ** 0.8
    if I <= 0.01: return
    sw, sh = W // 4, H // 4
    yy, xx = cached(e, 'g', lambda: np.mgrid[0:sh, 0:sw].astype(np.float32))
    c1 = np.float32(rgb(e.o.get('color'), (168, 92, 255))) / 255; c2 = np.float32(rgb(e.o.get('color2'), (255, 120, 205))) / 255
    gx = sw * (-0.3 + 1.6 * p)
    l1 = np.exp(-(((xx - gx) / (sw * 0.65)) ** 2 + ((yy - sh * 0.55) / (sh * 0.6)) ** 2))[..., None] * c1
    l2 = np.exp(-(((xx - (sw - gx)) / (sw * 0.55)) ** 2 + ((yy - sh * 0.25) / (sh * 0.45)) ** 2))[..., None] * c2
    leak = cv2.resize(np.clip(l1 + l2 * 0.9, 0, 1), (W, H), interpolation=cv2.INTER_LINEAR)
    small = cv2.resize(c.img, (sw, sh), interpolation=cv2.INTER_AREA)
    blur = cv2.resize(cv2.GaussianBlur(small, (0, 0), 1 + 5 * I), (W, H), interpolation=cv2.INTER_LINEAR)
    c.img = c.img * (1 - 0.65 * I) + blur * 0.65 * I
    c.img = 1 - (1 - c.img) * (1 - np.clip(leak * 1.15 * I + 0.12 * I, 0, 1))
    # vet sang trang xoay quanh nguoi
    lay = Image.new('L', (W // 2, H // 2), 0); d = ImageDraw.Draw(lay)
    ox, oy = c.fx / 2, (c.fy + c.fw * 1.2) / 2; rx, ry = W * 0.3, H * 0.1; rot = math.radians(-22)
    a0 = p * math.pi * 2.2; pts = []
    for u in np.linspace(0, 1, 60):
        a = a0 + u * math.pi * 1.3; x, y = rx * math.cos(a), ry * math.sin(a) * (0.6 + 0.6 * u)
        pts.append((ox + x * math.cos(rot) - y * math.sin(rot), oy + x * math.sin(rot) + y * math.cos(rot)))
    d.line(pts, fill=255, width=max(2, W // 300), joint='curve')
    a = np.asarray(lay, np.float32) / 255
    a = np.clip(a + cv2.GaussianBlur(a, (0, 0), W * 0.006) * 2.5, 0, 1)
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * I
    c.img = c.img * (1 - a) + a


# ---------------------------------------------------------------- highlight-pill
def _bar(W, L):
    h = max(4, W // 220); pad = W // 40
    im = Image.new('RGBA', (int(L) + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([pad, pad, pad + L, pad + h], h // 2, fill=(255, 255, 255, 255))
    g = im.filter(ImageFilter.GaussianBlur(pad / 3))
    return Image.alpha_composite(Image.alpha_composite(g, g), im)


@effect('highlight-pill', 'a glossy yellow pill with your key word in bold slanted type lands on your chest, a small line types in under it, white light bars streak behind your head')
def fx_highlight_pill(c, e):
    W, H = c.W, c.H; al = fade(c, e)
    ht = head_top(c, e)
    lens = (0.26, 0.38, 0.2)
    for i, L in enumerate(lens):
        b = cached(e, ('bar', i), lambda: _bar(W, W * L))
        q = ease_out((c.lt - 0.08 * i) / 0.55)
        if q <= 0: continue
        side = 1 if i % 2 == 0 else -1
        y = lerp(H * 0.16, ht + c.fw * 0.5, (0.1, 0.5, 0.85)[i])
        xe = W / 2 + side * W * (0.18 + 0.12 * i) + side * c.lt * W * 0.04
        x = lerp(W / 2 + side * W * 1.1, xe, q)
        place(c, b, x, y, 1, 0, al * 0.9, behind=True)
    q = pop(c, 0.05, 0.3)
    if q <= 0: return
    pi_ = cached(e, 'pill', lambda: pill(str(e.o.get('text', 'MARKETING')), int(W * 0.075), ink=DARK, kind='vnb',
                                         grad=((255, 232, 70), (250, 184, 0)), slant=True))
    y = clamp(c.fy + c.fw * 1.6, H * 0.45, H * 0.7); x = W / 2 * 0.5 + c.fx * 0.5
    place(c, pi_, x, y, 0.6 + 0.4 * q, 0, clamp(q * 2) * al, guard=True)
    sub = str(e.o.get('sub', '')).split()
    if sub:
        n = int(clamp((c.lt - 0.3) / max(0.3, e.d * 0.5)) * len(sub) + 0.999)
        if n > 0:
            t = cached(e, ('sub', n), lambda: text_img(' '.join(sub[:n]), int(W * 0.034), 'uim', (255, 255, 255), shadow=6))
            full = cached(e, 'subw', lambda: text_img(' '.join(sub), int(W * 0.034), 'uim', (255, 255, 255), shadow=6).width)
            place(c, t, x - full / 2 + t.width / 2, y + pi_.height * 0.48, 1, 0, al, guard=True)


# ---------------------------------------------------------------- question-frame
def _qbubble(d):
    pad = d // 5; im = Image.new('RGBA', (d + 2 * pad, d + 2 * pad), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
    g.ellipse([pad, pad, pad + d, pad + d], fill=(232, 34, 46, 255), outline=(255, 255, 255, 255), width=max(3, d // 14))
    t = text_img('?', int(d * 0.62), 'vnb', (255, 255, 255))
    im.alpha_composite(t, ((im.width - t.width) // 2, (im.height - t.height) // 2))
    return shadowed(im, d // 8, d // 14, 120)


@effect('question-frame', 'a red neon frame draws itself behind your head, red question bubbles pop at its corners, a big glowing yellow word lands on your chest with a white caption pill')
def fx_question_frame(c, e):
    W, H = c.W, c.H; al = fade(c, e)
    col = rgb(e.o.get('color'), (255, 46, 58))
    rw, rh = c.fw * 2.7, c.fw * 2.35; rx0, ry0 = c.fx - rw * 0.48, c.fy - rh * 0.62
    pr = ease_inout(c.lt / 0.4)
    if pr > 0:
        lw = max(4, W // 170); pad = int(W * 0.05)
        lay = Image.new('RGBA', (int(rw) + 2 * pad, int(rh) + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        pts = [(pad, pad), (pad + rw, pad), (pad + rw, pad + rh), (pad, pad + rh), (pad, pad)]
        total = 2 * (rw + rh); left = total * pr; path = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            seg = math.dist(a, b)
            if left <= 0: break
            u = min(1, left / seg); path.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)); left -= seg
        d.line(path, fill=col + (255,), width=lw, joint='curve')
        g = lay.filter(ImageFilter.GaussianBlur(W * 0.012))
        lay = Image.alpha_composite(Image.alpha_composite(g, g), lay)
        flick = 1.0 if c.lt > 0.5 else (0.7 + 0.3 * math.sin(c.lt * 60))
        comp(c, to_np(lay), rx0 - pad, ry0 - pad, al * flick, behind=True)
    bub = cached(e, 'bub', lambda: _qbubble(int(W * 0.075)))
    for i, (bx, by) in enumerate(((rx0, ry0 + rh * 0.3), (rx0 + rw, ry0 + rh * 0.52))):
        q = pop(c, 0.3 + 0.15 * i, 0.3)
        if q > 0: place(c, bub, bx, by + math.sin(c.lt * 4 + i * 2) * W * 0.005, q, (8 if i else -8) * math.sin(c.lt * 3 + i), clamp(q * 2) * al, guard=True)
    q = pop(c, 0.15, 0.3)
    if q <= 0: return
    wi = cached(e, 'w', lambda: ital_text(str(e.o.get('text', 'WHAT')), W * 0.62, int(W * 0.2), GOLD, glow=((255, 176, 0), 22), shadow=10))
    y = clamp(c.fy + c.fw * 1.75, H * 0.45, H * 0.72)
    place(c, wi, W / 2 * 0.5 + c.fx * 0.5, y, 0.5 + 0.5 * q, 0, clamp(q * 2) * al, guard=True)
    if e.o.get('sub'):
        k = clamp((c.lt - 0.45) / 0.2)
        if k > 0:
            sp = cached(e, 'sub', lambda: pill(str(e.o['sub']), int(W * 0.03), fill=(255, 255, 255), ink=(20, 20, 20), kind='uim'))
            place(c, sp, W / 2 * 0.5 + c.fx * 0.5, y + wi.height * 0.42, 0.9 + 0.1 * k, 0, k * al, guard=True)


# ---------------------------------------------------------------- serif-stack
@effect('serif-stack', 'an elegant stacked title above your head: a small word, one huge slanted serif word that wipes in from the left, a small tail word under it')
def fx_serif_stack(c, e):
    W, H = c.W, c.H; al = fade(c, e)
    parts = [s.strip() for s in str(e.o.get('text', 'Never|post|another reel')).split('|')]
    if len(parts) == 1: parts = ['', parts[0], '']
    elif len(parts) == 2: parts = [parts[0], parts[1], '']
    pre, main, post = parts[:3]
    col = rgb(e.o.get('color'), (255, 255, 255))
    mi = cached(e, 'm', lambda: fit_text(main, W * 0.66, 'didonei', int(W * 0.24), fill=col, shadow=10))
    ss = int(mi.height * 0.15)
    pi_ = cached(e, 'p', lambda: text_img(pre, ss, 'uim', (255, 255, 255), shadow=5)) if pre else None
    po = cached(e, 'q', lambda: text_img(post, ss, 'uim', (255, 255, 255), shadow=5)) if post else None
    bh_ = mi.height * 0.85 + (pi_.height * 0.4 if pi_ else 0) + (po.height * 0.4 if po else 0)
    cy, sc, behind = cached(e, 'spot', lambda: word_spot(c, bh_, None, tuck=0.12))
    my = cy + ((pi_.height * 0.2 if pi_ else 0) - (po.height * 0.2 if po else 0)) * sc
    mx = W / 2
    if pi_:
        k = ease_out(c.lt / 0.25)
        place(c, pi_, mx, my - mi.height * 0.36 * sc + (1 - k) * W * 0.02, sc, 0, k * al, behind=behind, guard=not behind)
    k = ease_out((c.lt - 0.12) / 0.4); cw = int(mi.width * k)
    if cw > 2:
        place(c, mi.crop((0, 0, cw, mi.height)), mx - (mi.width - cw) / 2 * sc, my, sc, 0, clamp(k * 2) * al, behind=behind, guard=not behind)
    if po:
        k = ease_out((c.lt - 0.45) / 0.3)
        if k > 0:
            place(c, po, mx + (mi.width * 0.4 - po.width / 2) * sc, my + mi.height * 0.33 * sc + (1 - k) * W * 0.015, sc, 0, k * al, behind=behind, guard=not behind)


if __name__ == '__main__':
    fx.main()
