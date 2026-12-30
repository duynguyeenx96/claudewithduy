"""Kiểu chữ phối 2 font: chữ chính + chữ viết tay, xếp bậc thang, màu ánh kim. Dùng bởi auto_caption.py."""
import os, re

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
F = dict(bevn='BeVietnamPro-Bold.ttf', monta='MontserratAlternates-SemiBold.ttf', saira='SairaExtraCondensed-ExtraBold.ttf',
         philo='Philosopher-Bold.ttf', playfair='PlayfairDisplay-wght.ttf', yeseva='YesevaOne-Regular.ttf',
         madi='MsMadi-Regular.ttf', meow='MeowScript-Regular.ttf', whisper='Whisper-Regular.ttf')
RATIO = dict(saira=1.28, madi=1.55, meow=1.35, whisper=1.6)      # font nét nhỏ thì vẽ to hơn cho cân mắt

# Ánh kim: tối -> giữa -> sáng -> giữa, chạy chéo qua cả hàng chữ
MAU = dict(
    trang=['#FFFFFF', '#FFFFFF', '#DCDCDF', '#FFFFFF'], bac=['#FFFFFF', '#B4B4B8', '#F2F2F4', '#C9C9CD'],
    champagne=['#B89C78', '#DAC2A1', '#FFFBE6', '#CDB28F'], dong=['#B08C69', '#CFB79F', '#FFF6EA', '#BE9A76'],
    thep=['#7D8D95', '#A9B7BE', '#EAF1F4', '#97A6AE'], xanh=['#3A68DC', '#4E8BF0', '#A5C4FF', '#5A92F2'],
    chanh=['#EDE592', '#FFFFC0', '#FFFFE4', '#F2EBA0'], teal=['#7FB0AA', '#A3D2CB', '#E6F8F5', '#8FC2BB'],
    hong=['#B87A71', '#D79D95', '#F8D5CF', '#C98C83'], cam=['#F58A2C', '#F9AE5E', '#FFDFA6', '#F39439'])

# số thứ tự trong ảnh thử = vị trí trong danh sách này. Thêm mẫu mới thì thêm xuống cuối để số cũ không đổi.
MAU_CHU = [  # tên, ngành, font chính, màu chính, font tay, màu tay, VIẾT HOA, mô tả
    ('ro-net',     'noi',        'bevn',     'champagne', 'madi',    'trang',     False, 'sans đậm vàng champagne, viết tay trắng'),
    ('mien-phi',   'noi',        'philo',    'trang',     'madi',    'chanh',     False, 'chữ có chân trắng, viết tay vàng chanh nhạt'),
    ('manh-me',    'noi',        'saira',    'bac',       'meow',    'trang',     True,  'chữ cao đậm VIẾT HOA màu bạc, viết tay trắng'),
    ('ven-song',   'bds',        'bevn',     'champagne', 'madi',    'xanh',      False, 'sans đậm champagne, viết tay xanh dương'),
    ('noi-that',   'bds',        'monta',    'thep',      'madi',    'chanh',     False, 'sans tròn màu thép, viết tay vàng chanh nhạt'),
    ('khac-biet',  'bds',        'monta',    'dong',      'whisper', 'trang',     True,  'sans tròn VIẾT HOA màu đồng, viết tay trắng'),
    ('thanh-lich', 'thoi-trang', 'playfair', 'trang',     'madi',    'teal',      False, 'chữ có chân trắng, viết tay xanh ngọc'),
    ('toi-gian',   'thoi-trang', 'monta',    'trang',     'whisper', 'bac',       True,  'sans tròn VIẾT HOA trắng, viết tay bạc'),
    ('mon-ngon',   'do-an',      'yeseva',   'cam',       'meow',    'trang',     False, 'chữ có chân đậm màu cam, viết tay trắng'),
    ('quan-quen',  'do-an',      'saira',    'chanh',     'meow',    'cam',       True,  'chữ cao đậm VIẾT HOA vàng nhạt, viết tay cam'),
    ('ve-chung',   'dam-cuoi',   'playfair', 'hong',      'madi',    'trang',     False, 'chữ có chân hồng đồng, viết tay trắng'),
    ('diu-dang',   'lam-dep',    'playfair', 'teal',      'whisper', 'champagne', False, 'chữ có chân xanh ngọc, viết tay champagne'),
]
TEN = [m[0] for m in MAU_CHU]
NHOM = {}
for m in MAU_CHU: NHOM.setdefault(m[1], []).append(m[0])


def hop_le(mau):
    return mau in TEN or (mau.startswith('tron-') and mau[5:] in NHOM)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def kim(hexa):
    """Từ một màu người dùng đưa: tự tạo dải ánh kim quanh màu đó."""
    c = rgb(hexa); mix = lambda k, to: '#%02X%02X%02X' % tuple(int(v + (to - v) * k) for v in c)
    return [mix(.18, 0), hexa, mix(.62, 255), mix(.08, 0)]


def sach(t):
    return t.strip('"“”').rstrip('.,;:…') or t


# từ đệm: để máy tự chọn thì không nhấn mấy chữ này
DEM = set('mà thì là và với của về ở để cho nên rồi nhưng cũng đã đang sẽ được bị có các những một cái này đó kia ấy nha nhé ạ à '
          'tất cả tại vì do bởi nếu khi trong ngoài trên dưới từ đến tới theo hay hoặc như lại ra vào vẫn còn chỉ'.split())


def viet_tay_duoc(w):
    """Chữ viết tay khó đọc: không dùng cho con số, tên viết tắt, tên riêng tiếng Anh, chữ quá dài."""
    t = re.sub(r'\W', '', w['w'])
    if not t or t.lower() in DEM or w.get('k') or re.search(r'\d', t) or len(t) > 8: return False
    return not (len(t) > 1 and t.isupper()) and not (t[:1].isupper() and t.isascii())


class Typo:
    def __init__(self, cap, st, W, H, dur):
        self.st, self.W, self.H = st, W, H
        self.unit = min(W, H * 9 / 16); self.fc = {}
        self.blocks = []
        for i, sc in enumerate(cap['screens']):
            b = self.block(sc, self.chon(sc, i), i)
            b['s'], b['e'] = sc['words'][0]['s'], sc['words'][-1]['e']; self.blocks.append(b)
        for i, b in enumerate(self.blocks):
            nxt = self.blocks[i + 1]['s'] if i + 1 < len(self.blocks) else dur
            b['show'] = (max(0, b['s'] - 0.05), min(nxt - 0.05 if i + 1 < len(self.blocks) else nxt, b['e'] + 0.6))
        m = int(self.unit * 0.05)
        self.strip_h = min(H, max([b['h'] for b in self.blocks] or [10]) + 2 * m); self.strip_h -= self.strip_h % 2
        self.y0 = max(0, min(H - self.strip_h, int(H * st['pos'] - self.strip_h / 2)))

    def chon(self, sc, i):
        m = sc.get('mau') or self.st['mau']
        if m.startswith('tron-'): ds = NHOM[m[5:]]; m = ds[i % len(ds)]
        return MAU_CHU[TEN.index(m)]

    # ----- font, chữ -----
    def font(self, khoa, sz):
        from PIL import ImageFont
        if (khoa, sz) not in self.fc:
            f = ImageFont.truetype(khoa if os.path.isabs(khoa) else os.path.join(FONTS, F[khoa]), sz)
            if khoa == 'playfair':
                try: f.set_variation_by_axes([620])
                except (OSError, NotImplementedError): pass
            self.fc[khoa, sz] = f
        return self.fc[khoa, sz]

    def chu(self, w, vai, sz, tp):
        """Một chữ: mặt nạ + hộp mực thật (tính từ điểm đặt chân chữ)."""
        from PIL import Image, ImageDraw
        khoa = tp[vai]; f = self.font(khoa, max(8, int(sz * RATIO.get(khoa, 1))))
        t = sach(w['w']); t = t.upper() if vai == 'C' and tp['hoa'] else t
        x0, y0, x1, y1 = f.getbbox(t, anchor='ls'); p = 3
        im = Image.new('L', (int(x1 - x0) + 2 * p + 1, int(y1 - y0) + 2 * p + 1), 0)
        ImageDraw.Draw(im).text((p - x0, p - y0), t, font=f, anchor='ls', fill=255)
        return dict(im=im, ox=x0 - p, oy=y0 - p, adv=f.getlength(t), s=w['s'], vai=vai, sz=sz)

    def hang(self, ws, vai, sz, tp):
        """Một hàng cùng vai: đặt chữ nối nhau trên cùng chân chữ. x, y tính từ đầu hàng."""
        out, x = [], 0
        for w in ws:
            c = self.chu(w, vai, sz, tp); c['x'], c['y'] = x, 0; out.append(c); x += c['adv'] + sz * (.26 if vai == 'C' else .3)
        return out

    @staticmethod
    def hop(cs):
        return (min(c['x'] + c['ox'] for c in cs), min(c['y'] + c['oy'] for c in cs),
                max(c['x'] + c['ox'] + c['im'].width for c in cs), max(c['y'] + c['oy'] + c['im'].height for c in cs))

    @staticmethod
    def doi(cs, dx, dy):
        for c in cs: c['x'] += dx; c['y'] += dy
        return cs

    def tha(self, tren, duoi, ho):
        """Thả hàng dưới xuống vừa đủ để nét không chạm hàng trên (so theo từng cột, nên dấu chữ lồng được vào khe)."""
        o = 6
        def bien(cs, day):
            b = {}
            for c in cs:
                k = max(1, c['im'].width // o); im = c['im'].resize((k, c['im'].height)); px = im.load()
                for i in range(k):
                    ys = [y for y in range(0, im.height, 2) if px[i, y] > 40]
                    if ys:
                        q = int((c['x'] + c['ox'] + (i + .5) * c['im'].width / k) // o)
                        v = c['y'] + c['oy'] + (max(ys) if day else min(ys)); b[q] = (max if day else min)(b.get(q, v), v)
            return b
        a, b = bien(tren, True), bien(duoi, False)
        d = [a[q + j] - v for q, v in b.items() for j in (-1, 0, 1) if q + j in a]
        return self.doi(duoi, 0, (max(d) if d else self.hop(tren)[3] - self.hop(duoi)[1]) + ho)

    # ----- xếp chữ -----
    def chia(self, ws, tp, big):
        """Chia chữ chính thành 1-2 hàng, một hàng to một hàng nhỏ. Từ khoá luôn ở hàng to."""
        if len(ws) == 1: return [(ws, 1.0)]
        dai = lambda x, k: sum(self.chu(w, 'C', big, tp)['adv'] for w in x) * k + big * .26 * k * (len(x) - 1)
        khoa = next((i for i, w in enumerate(ws) if w.get('k')), None); best = None
        for k in range(1, len(ws)):
            for r1, r2 in ((.6, 1.0), (1.0, .66)):
                if khoa is not None and (khoa < k) != (r1 == 1.0): continue
                a, b = dai(ws[:k], r1), dai(ws[k:], r2)
                d = max(a, b) + abs(a - b) * .5 + (0 if r2 == 1.0 else big * .35)
                if best is None or d < best[0]: best = (d, [(ws[:k], r1), (ws[k:], r2)])
        return best[1]

    def block(self, sc, m, i):
        ws = sc['words']; st = self.st; n = len(ws)
        tp = dict(C=st['font'] or m[2], T=st['font_tay'] or m[4], hoa=m[6] or st['upper'])
        cm = kim(st['mau_chinh']) if st['mau_chinh'] else MAU[m[3]]
        ct = kim(st['mau_tay']) if st['mau_tay'] else MAU[m[5]]
        if not st['anh_kim']: cm, ct = [cm[1]] * 4, [ct[1]] * 4
        big = self.unit * st['size'] * (1.2 if n <= 2 else 1.0)
        # chữ nào viết tay: "v": true trong caption.json, không có thì tự chọn chữ đầu hoặc cuối, luân phiên theo màn
        tay = [j for j, w in enumerate(ws) if w.get('v')]
        if tay and tay[0] == 0: kieu, k = 'dau', len(tay)
        elif tay and tay[-1] == n - 1: kieu, k = 'cuoi', len(tay)
        else:
            d, c = n > 1 and viet_tay_duoc(ws[0]), n > 1 and viet_tay_duoc(ws[-1])
            kieu = 'dau' if d and (not c or i % 3 == 1) else 'cuoi' if c else 'khong'; k = 1
            if kieu == 'cuoi' and n >= 5 and viet_tay_duoc(ws[-2]) and len(ws[-1]['w'] + ws[-2]['w']) <= 9 \
                    and ws[-2]['w'][-1:] not in ',.;:?!': k = 2
        if k >= n: kieu = 'tay'
        chinh = [] if kieu == 'tay' else ws[k:] if kieu == 'dau' else ws[:-k] if kieu == 'cuoi' else ws
        rows = []; ho = big * .17
        if kieu == 'tay':
            rows = [self.hang(ws, 'T', big, tp)]
        else:
            hs = [self.hang(x, 'C', big * r, tp) for x, r in self.chia(chinh, tp, big)]
            if kieu == 'dau':
                t = self.hang(ws[:k], 'T', big, tp); x1 = self.hop(t)[2]
                self.doi(hs[0], x1 + big * .06 - self.hop(hs[0])[0], -big * .12 if len(hs) > 1 else 0); rows = [t, hs[0]]
                if len(hs) > 1:
                    self.doi(hs[1], x1 * .62 - self.hop(hs[1])[0], 0); self.tha(t + hs[0], hs[1], ho); rows.append(hs[1])
            else:
                rows = [hs[0]]
                if len(hs) > 1:                                  # bậc thang: hàng dưới lệch sang phải hoặc trái một chút
                    a, b = self.hop(hs[0]), self.hop(hs[1]); lech = big * (.35, -.3, .55)[i % 3]
                    self.doi(hs[1], a[0] + (lech if b[2] - b[0] > a[2] - a[0] else abs(lech)) - b[0], 0)
                    self.tha(hs[0], hs[1], ho); rows.append(hs[1])
                if kieu == 'cuoi':
                    t = self.hang(ws[-k:], 'T', big, tp); cu = [c for r in rows for c in r]; a, b = self.hop(cu), self.hop(t)
                    if n <= 3 and len(rows) == 1 and (a[2] - a[0] + b[2] - b[0]) < self.W * .8:      # câu ngắn: nằm cùng hàng
                        self.doi(t, a[2] + big * .1 - b[0], big * .14)
                    else:                                        # nằm dưới, thò ra bên phải
                        x = max(a[2] + big * .3 - (b[2] - b[0]), a[0] + big * .5); self.doi(t, x - b[0], 0); self.tha(cu, t, ho * .5)
                    rows.append(t)
        ca = [c for r in rows for c in r]; x0, y0, x1, y1 = self.hop(ca)
        tl = min(1.0, self.W * .86 / (x1 - x0), self.H * .3 / (y1 - y0))
        if tl < .985 and not sc.get('_nho'):                      # rộng quá: xếp lại với cỡ nhỏ hơn
            self.st = dict(st, size=st['size'] * tl * .99)
            try: return self.block(dict(sc, _nho=1), m, i)
            finally: self.st = st
        self.doi(ca, (self.W - (x1 - x0)) / 2 - x0, -y0)
        for r in rows: self.to_mau(r, ct if r[0]['vai'] == 'T' else cm)
        return dict(chu=sorted(ca, key=lambda c: c['s']), h=int(y1 - y0) + 1)

    def to_mau(self, r, stops):
        from PIL import Image, ImageFilter
        x0, y0, x1, y1 = self.hop(r); w, h = max(1, x1 - x0), max(1, y1 - y0)
        dx, dy = .94, .34; L = w * dx + h * dy; cs = [rgb(s) for s in stops]
        lut = []
        for ch in range(3):
            for v in range(256):
                q = v / 255 * (len(cs) - 1); j = min(int(q), len(cs) - 2); lut.append(int(cs[j][ch] + (cs[j + 1][ch] - cs[j][ch]) * (q - j)))
        for c in r:
            a, b = c['x'] + c['ox'] - x0, c['y'] + c['oy'] - y0; k = 255 / L
            g = Image.linear_gradient('L').transform(c['im'].size, Image.Transform.AFFINE,
                                                     (0, 0, 128, dx * k, dy * k, (a * dx + b * dy) * k), Image.Resampling.BILINEAR)
            c['mau'] = Image.merge('RGB', (g, g, g)).point(lut)
            p = c['pad'] = max(4, int(c['sz'] * .2)); s = Image.new('L', (c['im'].width + 2 * p, c['im'].height + 2 * p), 0)
            s.paste(c['im'], (p, p)); c['bong'] = s.filter(ImageFilter.GaussianBlur(p * .42)).point(lambda v: min(255, int(v * .85)))

    # ----- từng khung hình -----
    def tien(self, b, t):
        ra = min(1.0, max(0.0, (b['show'][1] - t) / .1))
        return tuple(round(min(1, max(0, (t - c['s'] + .05) / (.34 if c['vai'] == 'T' else .2))), 2) for c in b['chu']) + (round(ra, 1),)

    def ve(self, b, key):
        """key = tien(): mức hiện của từng chữ. Chữ chính trồi lên, chữ viết tay hiện dần từ trái qua như đang viết."""
        from PIL import Image, ImageChops
        img = Image.new('RGBA', (self.W, self.strip_h), (0, 0, 0, 0)); top = (self.strip_h - b['h']) // 2; ra = key[-1]; ve = []
        for c, p in zip(b['chu'], key):
            if p <= 0 or ra <= 0: continue
            q = 1 - (1 - p) ** 3; mk, bg, dy = c['im'], c['bong'], 0
            if c['vai'] == 'T':
                if p < 1:
                    w = mk.width; mem = max(8, w * .25); moc = (w + mem) * p      # mép quét mềm chạy từ trái qua phải
                    def quet(im, le):
                        g = Image.new('L', (im.width, 1))
                        g.putdata([int(max(0, min(1, (moc - (x - le)) / mem)) * 255) for x in range(im.width)])
                        return ImageChops.multiply(im, g.resize(im.size))
                    mk, bg = quet(mk, 0), quet(bg, c['pad'])
                a = ra
            else: a = q * ra; dy = (1 - q) * c['sz'] * .16
            if a < 1: mk, bg = mk.point(lambda v: int(v * a)), bg.point(lambda v: int(v * a))
            x, y = int(c['x'] + c['ox']), int(top + c['y'] + c['oy'] + dy)
            ve.append((c['mau'], mk, bg, x, y, c['pad']))
        for lop in (0, 1):                                       # bóng của mọi chữ nằm dưới mọi chữ
            for mau, mk, bg, x, y, p in ve:
                if lop == 0: src, m_, xx, yy = Image.new('RGB', bg.size, (0, 0, 0)), bg, x - p, y - p + max(1, p // 6)
                else: src, m_, xx, yy = mau, mk, x, y
                l = Image.merge('RGBA', (*src.split(), m_)); cx, cy = max(0, -xx), max(0, -yy)
                if cx < l.width and cy < l.height and xx < self.W and yy < self.strip_h:
                    img.alpha_composite(l, (max(0, xx), max(0, yy)), (cx, cy))
        return img


def nen_toi(W, H, pos, dam):
    """Lớp tối dần ở nửa dưới khung, để nét chữ mảnh đọc được trên áo sáng."""
    from PIL import Image
    a, z = H * max(0, pos - .28), H * min(1, pos + .02); k = 255 / max(1, z - a)
    g = Image.linear_gradient('L').transform((1, H), Image.Transform.AFFINE, (0, 0, 128, 0, k, -a * k), Image.Resampling.BILINEAR)
    px = g.load()
    for y in range(H): px[0, y] = int(max(0, min(1, (y - a) / (z - a))) ** 1.3 * 255 * dam)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); im.putalpha(g.resize((W, H))); return im


def anh_thu(cap, st, khung, nhom=None, man=None):
    """Ảnh lưới: mỗi ô là một mẫu, đặt lên khung hình và câu nói thật của video."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = khung.size; ds = [m for m in MAU_CHU if not nhom or m[1] == nhom]
    cot = min(3 if W < H else 2, len(ds)); cw = 560 if W < H else 840; tl = cw / W
    c0, c1 = (max(0, st['pos'] - .36), min(1, st['pos'] + .2)) if W < H else (0, 1)
    ch = int(H * (c1 - c0) * tl); dau = 52; hang = -(-len(ds) // cot); g = 16
    tam = Image.new('RGB', (cot * (cw + g) + g, hang * (ch + dau + g) + g), (24, 24, 26)); d = ImageDraw.Draw(tam)
    f = ImageFont.truetype(os.path.join(FONTS, F['bevn']), 26)
    nen = khung.convert('RGBA')
    if st['nen_toi'] > 0: nen.alpha_composite(nen_toi(W, H, st['pos'], st['nen_toi']))
    for n, m in enumerate(ds):
        ty = Typo(dict(screens=[dict(cap['screens'][man], mau=m[0])]), st, W, H, 1e6); b = ty.blocks[0]; o = nen.copy()
        o.alpha_composite(ty.ve(b, tuple([1.0] * len(b['chu']) + [1.0])), (0, ty.y0))
        o = o.crop((0, int(H * c0), W, int(H * c0) + int(ch / tl))).convert('RGB').resize((cw, ch))
        x, y = g + (n % cot) * (cw + g), g + (n // cot) * (ch + dau + g)
        tam.paste(o, (x, y + dau)); d.text((x + 4, y + 36), f'{TEN.index(m[0]) + 1}. {m[0]}', font=f, anchor='ls', fill=(255, 255, 255))
        d.text((x + cw - 4, y + 36), m[1], font=f, anchor='rs', fill=(150, 150, 155))
    return tam
