#!/usr/bin/env python3
"""Auto Caption: phụ đề hiện theo lời nói cho video dọc.

  python3 auto_caption.py plan <video> [--srt file.srt] [--style tên] [--set khoá=giá_trị ...]
  python3 auto_caption.py plan --srt file.srt [--size 1080x1920]           # chỉ có .srt, không có video
  python3 auto_caption.py style <video|.srt> [--style tên] [--set khoá=giá_trị ...] [--save tên]
  python3 auto_caption.py styles                                            # liệt kê kiểu có sẵn + kiểu đã lưu
  python3 auto_caption.py mau <video> [--nhom tên] [--man số]                # ảnh thử mọi mẫu chữ 2 font trên khung hình thật
  python3 auto_caption.py render <video|.srt> [--overlay]
  python3 auto_caption.py doctor [--fix]                                    # kiểm tra máy

Nối với plugin khác qua file <video>.words.json (cùng định dạng với Cắt thô và FX Pack):
  - có sẵn thì dùng luôn, không nghe lại (ví dụ chạy trên x_cat.mp4 của Cắt thô);
  - render ghi <tên>_caption.words.json = lời đã sửa, để FX Pack chạy tiếp trên <tên>_caption.mp4.
"""
import argparse, difflib, json, os, re, subprocess, sys, tempfile, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import typo
FONTS = os.path.join(os.path.dirname(HERE), 'fonts')
VIDEO_EXT = ('.mp4', '.mov', '.m4v', '.mkv', '.webm', '.avi')
USER_STYLES = os.path.expanduser('~/.claudewithduy/auto-caption-styles.json')

# Mọi khoá chỉnh được. Màu dạng #RRGGBB.
BASE = dict(
    color='#FFFFFF',      # màu chữ
    active='#FFFFFF',     # màu chữ đang nói
    dim=0.55,             # độ hiện của chữ chưa nói (1 = hiện rõ luôn)
    outline='#000000',    # màu viền chữ
    outline_w=0.0,        # độ dày viền, theo cỡ chữ (0 = không viền, 0.08 = viền vừa)
    shadow=True,          # bóng đổ mờ dưới chữ
    bounce=0.0,           # chữ đang nói nảy to thêm bao nhiêu (0 = không nảy, 0.15 = nảy vừa)
    box='none',           # nền: none | word (ô màu sau chữ đang nói) | line (hộp sau cả dòng)
    box_color='#FFD60A',  # màu nền
    box_alpha=1.0,        # độ đậm nền
    size=0.068,           # cỡ chữ, theo bề ngang khung dọc
    key_scale=1.3,        # từ khoá to hơn chữ thường bao nhiêu lần (1 = không làm to)
    words='3-6',          # số chữ mỗi màn
    weight='bold',        # bold | extrabold (font kèm sẵn Be Vietnam Pro)
    font='',              # đường dẫn file font riêng .ttf/.otf (bỏ trống = Be Vietnam Pro)
    upper=False,          # viết hoa toàn bộ
    pos=0.70,             # tâm phụ đề theo chiều cao (0 = mép trên, 1 = mép dưới)
    # --- chỉ cho mẫu chữ 2 font ---
    mau='',               # tên mẫu (ro-net, ven-song…) hoặc tron-<ngành>; bỏ trống = phụ đề thường
    mau_chinh='',         # đổi màu chữ chính của mẫu (#RRGGBB, bỏ trống = màu của mẫu)
    mau_tay='',           # đổi màu chữ viết tay của mẫu
    font_tay='',          # file font viết tay riêng (chữ chính dùng khoá font)
    anh_kim=True,         # màu chuyển sắc ánh kim (tắt = màu phẳng)
    nen_toi=0.6,          # phủ tối nửa dưới khung cho chữ nổi (0 = không phủ)
)
PRESETS = {
    'tu-nhien': {},
    'vang-nay': dict(active='#FFD60A', dim=1.0, outline_w=0.09, bounce=0.16, size=0.078, key_scale=1.2,
                     words='2-4', weight='extrabold'),
    'nen-mau': dict(active='#111111', dim=1.0, box='word', box_color='#FFD60A', size=0.074, key_scale=1.15,
                    words='2-4', weight='extrabold'),
    'hop-toi': dict(dim=0.6, box='line', box_color='#000000', box_alpha=0.6, shadow=False, key_scale=1.15),
}
for _t in typo.TEN: PRESETS[_t] = dict(mau=_t, size=0.115)
for _n in typo.NHOM:
    if len(typo.NHOM[_n]) > 1: PRESETS['tron-' + _n] = dict(mau='tron-' + _n, size=0.115)
DESC = {
    'tu-nhien': 'chữ trắng, chưa nói thì mờ, tới lúc nói sáng lên, từ khoá to hơn, không viền (mặc định)',
    'vang-nay': 'mỗi lần 2-4 chữ, chữ đang nói vàng và nảy nhẹ, viền đen',
    'nen-mau': 'mỗi lần 2-4 chữ, chữ đang nói nằm trong ô màu vàng, chữ tối, không nảy',
    'hop-toi': 'cả dòng nằm trong hộp đen mờ, chữ chưa nói mờ',
}


DESC.update({m[0]: m[7] for m in typo.MAU_CHU})
DESC.update({'tron-' + n: 'mỗi màn một mẫu, trộn trong ngành: ' + ', '.join(ds) for n, ds in typo.NHOM.items()})


def user_styles():
    try: return json.load(open(USER_STYLES, encoding='utf-8'))
    except (OSError, ValueError): return {}


def resolve(name, sets, start=None):
    st = dict(BASE)
    if start: st.update(start)
    if name:
        mine = user_styles()
        if re.fullmatch(r'\d+', name) and name not in mine:      # số trong ảnh thử
            if not 1 <= int(name) <= len(typo.TEN): sys.exit(f'Chỉ có mẫu số 1 đến {len(typo.TEN)}.')
            name = typo.TEN[int(name) - 1]
        if name in mine: st = dict(BASE, **mine[name])
        elif name in PRESETS: st = dict(BASE, **PRESETS[name])
        else: sys.exit(f'Không có kiểu "{name}". Có: {", ".join(list(PRESETS) + list(mine))}')
    for kv in sets or []:
        k, _, v = kv.partition('=')
        k = k.strip(); v = v.strip()
        if k not in BASE: sys.exit(f'Không có khoá "{k}". Khoá chỉnh được: {", ".join(BASE)}')
        d = BASE[k]
        if isinstance(d, bool): v = v.lower() in ('1', 'true', 'yes', 'co', 'có', 'on')
        elif isinstance(d, float): v = float(v.replace(',', '.'))
        elif k == 'mau':
            if v.isdigit() and 1 <= int(v) <= len(typo.TEN): v = typo.TEN[int(v) - 1]
            if v and not typo.hop_le(v): sys.exit(f'mau: không có "{v}". Có: {", ".join(typo.TEN)}, tron-<{"|".join(typo.NHOM)}>')
        elif k in ('mau_chinh', 'mau_tay') and not v: pass
        elif k in ('color', 'active', 'outline', 'box_color', 'mau_chinh', 'mau_tay'):
            v = v if v.startswith('#') else '#' + v
            if not re.fullmatch(r'#[0-9A-Fa-f]{6}', v): sys.exit(f'{k}: màu phải dạng #RRGGBB')
        elif k == 'box' and v not in ('none', 'word', 'line'): sys.exit('box: none | word | line')
        elif k == 'words' and not re.fullmatch(r'\d+-\d+', v): sys.exit('words: dạng 3-6')
        elif k == 'weight' and v not in ('bold', 'extrabold'): sys.exit('weight: bold | extrabold')
        elif k in ('font', 'font_tay') and v:
            v = os.path.abspath(os.path.expanduser(v.strip('"\'')))
            if not os.path.isfile(v): sys.exit(f'font: không thấy file {v}')
            miss = vn_missing(v)
            if miss is None: sys.exit(f'font: không mở được {v} (cần file .ttf hoặc .otf)')
            if miss: sys.exit(f'font: {os.path.basename(v)} thiếu dấu tiếng Việt ({miss}). Chọn font khác.')
        st[k] = v
    return st


VN_TEST = 'ăâđêôơưạảãáàặẫỡựỹộềẩĂÂĐÊÔƠƯẶỰỘỀ'


def vn_missing(path):
    """Chữ tiếng Việt font không có (vẽ ra giống ô thiếu chữ). None = không mở được font."""
    try:
        from PIL import ImageFont
        f = ImageFont.truetype(path, 48)
    except Exception:
        return None
    def bits(ch):
        m = f.getmask(ch); return (m.size, bytes(m))
    tofu = {bits('\uE000'), bits('\uFFFF'), bits('\u0378')}
    return ''.join(ch for ch in VN_TEST if bits(ch) in tofu or bits(ch)[0][0] == 0)


def need(mod, pip):
    try:
        return __import__(mod)
    except ImportError:
        print(f'Cài {pip} (một lần)...', flush=True)
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', pip], check=True)
        return __import__(mod)


def probe(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                          'stream=width,height,r_frame_rate:stream_side_data=rotation:format=duration',
                          '-of', 'json', path], capture_output=True, text=True, check=True).stdout
    j = json.loads(out); st = j['streams'][0]
    w, h = st['width'], st['height']
    rot = next((abs(int(sd.get('rotation', 0))) for sd in st.get('side_data_list', []) if 'rotation' in sd), 0)
    if rot in (90, 270): w, h = h, w
    n, d = st['r_frame_rate'].split('/')
    has_audio = bool(json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries',
                     'stream=index', '-of', 'json', path], capture_output=True, text=True).stdout or '{}').get('streams'))
    return dict(W=w, H=h, fps=min(float(n) / float(d), 60.0), dur=float(j['format']['duration']), audio=has_audio)


def ts(x):
    ms = int(round(x * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def parse_srt(path):
    txt = open(path, encoding='utf-8-sig').read().replace('\r', '')
    cues = []
    for block in re.split(r'\n\s*\n', txt.strip()):
        m = re.search(r'(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)', block)
        if not m: continue
        g = [int(x) for x in m.groups()]
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        text = ' '.join(re.sub(r'<[^>]+>|\{[^}]+\}', '', l) for l in block[m.end():].strip().split('\n'))
        if text.strip(): cues.append((s, e, text.split()))
    return cues


def srt_words(cues):
    """Chia thời gian mỗi dòng .srt cho các chữ theo độ dài chữ (tiếng Việt: 1 chữ = 1 âm tiết)."""
    out = []
    for s, e, toks in cues:
        wt = [len(t) + 2 for t in toks]; tot = sum(wt); t = s
        for tok, k in zip(toks, wt):
            d = (e - s) * k / tot
            out.append({'w': tok, 's': round(t, 2), 'e': round(t + d, 2)}); t += d
    return out


def norm(w):
    return re.sub(r'[^\w%]', '', unicodedata.normalize('NFC', w.lower()))


def align(srt_w, heard):
    """Giữ chữ của .srt, lấy thời gian từ lời nghe được ở những chữ khớp."""
    a = [norm(w['w']) for w in srt_w]; b = [norm(w['w']) for w in heard]
    hit = 0
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            srt_w[blk.a + k]['s'] = heard[blk.b + k]['s']; srt_w[blk.a + k]['e'] = heard[blk.b + k]['e']; hit += 1
    for i in range(1, len(srt_w)):
        if srt_w[i]['s'] < srt_w[i - 1]['s']: srt_w[i]['s'] = srt_w[i - 1]['e']
        srt_w[i]['e'] = max(srt_w[i]['e'], srt_w[i]['s'] + 0.05)
    return hit


def tidy(words):
    """Ghép mảnh máy nghe tách rời: "14" ".000" -> "14.000", dấu câu đứng riêng -> dính vào chữ trước."""
    out = []
    for w in words:
        t = w['w'].strip()
        if not t: continue
        if out and (re.match(r'^[.,]\d', t) or not re.search(r'\w', t)):
            out[-1] = dict(out[-1], w=out[-1]['w'] + t, e=w['e']); continue
        out.append(dict(w, w=t))
    return out


def has_vn_mark(t):
    """Có dấu tiếng Việt (đ, â, ơ, sắc huyền…): chữ hoa kiểu này thường là đầu câu bị máy nghe bỏ dấu chấm, không phải tên riêng."""
    return any(c in 'đĐ' or unicodedata.decomposition(c) for c in t if c.isalpha() and ord(c) > 127)


def sentence_start(w, prev):
    return w['w'][:1].isupper() and has_vn_mark(w['w']) and prev is not None and prev['w'][-1:] not in '.?!,;:'


def is_key(w, first):
    t = w.strip('.,!?;:"“”()')
    return bool(re.search(r'\d', t)) or (not first and t[:1].isupper() and not has_vn_mark(t))


def chunk(words, st, keep_keys=False):
    lo, hi = (int(x) for x in st['words'].split('-'))
    words = tidy(words)
    screens, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if nxt is None: break
        gap = nxt['s'] - w['e']; n = len(cur)
        punct = w['w'][-1:] in '.?!,;:'
        if sentence_start(nxt, w) and n >= 2:                                  # máy nghe bỏ dấu chấm: "dựng Tất cả"
            screens.append(cur); cur = []; continue
        glue = w['w'][:1].isupper() and nxt['w'][:1].isupper() and not punct   # "Claude Code" không tách
        ends = nxt['w'][-1:] in '.?!' and gap < 0.35                            # chữ sau kết câu: cho dài thêm 1 chữ
        if (n >= hi and not glue and not (ends and n == hi)) or n > hi \
                or (n >= lo and (punct or gap >= 0.35)) or gap >= 0.8 or w['w'][-1:] in '.?!':
            screens.append(cur); cur = []
    if cur:
        prev = screens[-1] if screens else None
        if prev and len(cur) < lo and cur[0]['s'] - prev[-1]['e'] < 0.35 and prev[-1]['w'][-1:] not in '.?!':
            both = prev + cur
            if len(both) <= hi + 1: screens[-1] = both
            else: k = len(both) // 2; screens[-1:] = [both[:k], both[k:]]
        else:
            screens.append(cur)
    out = []
    for sc in screens:
        if keep_keys:
            out.append({'words': [dict(w, k=bool(w.get('k'))) for w in sc]}); continue
        keys = [j for j, w in enumerate(sc) if is_key(w['w'], j == 0)]
        out.append({'words': [dict(w, k=(j == keys[0]) if keys else False) for j, w in enumerate(sc)]})
    return out


def show(cap, path):
    for i, sc in enumerate(cap['screens'], 1):
        ws = sc['words']
        txt = ' '.join(f"[{w['w']}]" if w.get('k') else w['w'] for w in ws)
        print(f"{i:02d}  {ws[0]['s']:6.2f}-{ws[-1]['e']:<6.2f} {txt}")
    print(f"\n{len(cap['screens'])} màn. [chữ] = từ khoá làm to. File: {path}")
    print('Kiểu: ' + ', '.join(f'{k}={v}' for k, v in cap['style'].items() if v != ''))


def base_of(path):
    return os.path.splitext(path)[0]


def load_cap(inp):
    cj = base_of(inp) + '.caption.json'
    if not os.path.exists(cj): sys.exit(f'Chưa có {cj}: chạy plan trước.')
    return cj, json.load(open(cj, encoding='utf-8'))


def save_cap(cj, cap):
    json.dump(cap, open(cj, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def cmd_plan(a):
    video = a.input if a.input and a.input.lower().endswith(VIDEO_EXT) else None
    srt = a.srt or (a.input if a.input and a.input.lower().endswith('.srt') else None)
    if not video and not srt: sys.exit('Cần một video hoặc một file .srt.')
    st = resolve(a.style or 'tu-nhien', a.set)
    info = None
    if video:
        info = probe(video)
        if not info['audio'] and not srt:
            sys.exit('Video không có tiếng và không có file .srt: không có lời để làm phụ đề. Gửi file có tiếng.')
    heard = None
    if video and info['audio']:
        wj = base_of(video) + '.words.json'
        if os.path.exists(wj):
            print(f'Dùng lời đã có: {wj} (Cắt thô / FX Pack / lần chạy trước), không nghe lại.')
        else:
            subprocess.run([sys.executable, os.path.join(HERE, 'words.py'), video], check=True)
        heard = json.load(open(wj, encoding='utf-8'))
    if srt:
        words = srt_words(parse_srt(srt))
        if not words: sys.exit('File .srt không có dòng nào đọc được.')
        if heard:
            hit = align(words, heard)
            note = f'Lời lấy từ .srt, thời gian từng chữ lấy từ video ({hit}/{len(words)} chữ khớp tiếng).'
        else:
            note = 'Chỉ có .srt: thời gian từng chữ là ước lượng, khớp tiếng kém hơn khi có video.'
    else:
        words = heard
        note = 'Lời do máy nghe: đọc lại, sửa tên riêng / tiếng Anh trước khi dựng.'
    if not words: sys.exit('Không nghe được chữ nào trong video.')
    if not info:
        W, H = (int(x) for x in a.size.split('x'))
        info = dict(W=W, H=H, fps=30.0, dur=words[-1]['e'] + 0.5, audio=False)
    out = base_of(video or srt) + '.caption.json'
    cap = dict(video=video, W=info['W'], H=info['H'], fps=info['fps'], dur=info['dur'], style=st,
               screens=chunk(words, st))
    save_cap(out, cap)
    print(note + '\n'); show(cap, out)


def cmd_style(a):
    cj, cap = load_cap(a.input)
    old = cap['style']
    st = resolve(a.style, a.set, start=old)
    if st['words'] != old['words']:      # đổi số chữ mỗi màn: chia lại, giữ chữ đã sửa và từ khoá đã chọn
        flat = [w for sc in cap['screens'] for w in sc['words']]
        cap['screens'] = chunk(flat, st, keep_keys=True)
    cap['style'] = st
    save_cap(cj, cap)
    if a.save:
        mine = user_styles(); mine[a.save] = {k: v for k, v in st.items() if v != BASE[k]}
        os.makedirs(os.path.dirname(USER_STYLES), exist_ok=True)
        json.dump(mine, open(USER_STYLES, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'Đã lưu kiểu "{a.save}" vào {USER_STYLES}: lần sau dùng --style {a.save}.')
    show(cap, cj)


def cmd_styles(a):
    print('Kiểu có sẵn:')
    for k in PRESETS: print(f'  {str(typo.TEN.index(k) + 1) + '.' if k in typo.TEN else '':3s} {k:16s} {DESC[k]}')
    mine = user_styles()
    if mine:
        print('Kiểu đã lưu:')
        for k, v in mine.items(): print(f'  {k:10s} ' + ', '.join(f'{a}={b}' for a, b in v.items()))
    print('\nKhoá chỉnh được (--set khoá=giá_trị):')
    for k, v in BASE.items(): print(f'  {k}={v}')


def cmd_doctor(a):
    """Kiểm tra máy trước khi dùng. --fix: tự cài gói Python còn thiếu (Pillow, faster-whisper)."""
    import importlib.util, shutil, glob
    ok = lambda m: print(f'  [ok]    {m}')
    bad = lambda m, fix: print(f'  [thiếu] {m}\n          cách sửa: {fix}')
    opt = lambda m: print(f'  [tuỳ]   {m}')
    need_fix, hard = [], False
    print('Auto Caption · kiểm tra máy')
    v = sys.version_info
    if v >= (3, 9): ok(f'Python {v.major}.{v.minor} ({sys.executable})')
    else: bad(f'Python {v.major}.{v.minor}: cần 3.9 trở lên', 'cài Python mới từ python.org'); hard = True
    brew = 'macOS: brew install ffmpeg · Windows: winget install ffmpeg · Linux: sudo apt install ffmpeg'
    for tool in ('ffmpeg', 'ffprobe'):
        if shutil.which(tool): ok(tool)
        else: bad(tool, brew); hard = True
    if shutil.which('ffmpeg'):
        enc = subprocess.run(['ffmpeg', '-hide_banner', '-encoders'], capture_output=True, text=True).stdout
        for e, why in (('libx264', 'xuất video .mp4'), ('prores_ks', 'xuất lớp phụ đề trong suốt .mov')):
            if e in enc: ok(f'ffmpeg có {e} ({why})')
            else: bad(f'ffmpeg thiếu {e} ({why})', 'cài bản ffmpeg đầy đủ: ' + brew)
    if importlib.util.find_spec('PIL'): ok('Pillow (vẽ chữ)')
    else: bad('Pillow (vẽ chữ)', 'chạy lại với --fix, hoặc: python3 -m pip install Pillow'); need_fix.append('Pillow')
    if importlib.util.find_spec('mlx_whisper'): ok('mlx-whisper (nghe lời, chip Apple)')
    elif importlib.util.find_spec('faster_whisper'): ok('faster-whisper (nghe lời)')
    else:
        opt('chưa có trình nghe lời: chỉ cần khi đưa video không kèm .srt; lần đầu nghe sẽ tự cài faster-whisper (~1 phút)')
        if a.fix: need_fix.append('faster-whisper')
    for f in ['BeVietnamPro-ExtraBold.ttf', *typo.F.values()]:
        if os.path.exists(os.path.join(FONTS, f)): ok(f'font {f}')
        else: bad(f'font {f}', 'cài lại plugin: /plugin install auto-caption@claudewithduy'); hard = True
    for name, sv in user_styles().items():          # font riêng trong kiểu đã lưu
        fp = sv.get('font')
        if not fp: continue
        if not os.path.isfile(fp): bad(f'kiểu "{name}": không thấy font {fp}', 'chép lại font hoặc --set font= để dùng font khác')
        elif importlib.util.find_spec('PIL'):
            miss = vn_missing(fp)
            if miss: bad(f'kiểu "{name}": font {os.path.basename(fp)} thiếu dấu ({miss})', 'chọn font khác có đủ dấu tiếng Việt')
            else: ok(f'kiểu "{name}": font {os.path.basename(fp)} đủ dấu tiếng Việt')
    # plugin cùng kho đã cài: chỉ để gợi ý nối, không bắt buộc
    roots = glob.glob(os.path.expanduser('~/.claude/plugins/cache/*/*')) + glob.glob(os.path.expanduser('~/.claude/plugins/marketplaces/*/plugins/*'))
    have = sorted({os.path.basename(r) for r in roots} & {'cat-tho', 'fx-pack-1', 'fx-pack-2'})
    if have: ok('nối được với plugin đã cài: ' + ', '.join(have) + ' (dùng chung <video>.words.json, không nghe lại)')
    else: opt('chưa có Cắt thô / FX Pack: Auto Caption vẫn chạy một mình bình thường')
    if a.fix and need_fix:
        print('\nCài: ' + ', '.join(need_fix))
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *need_fix], check=True); print('  xong')
        need_fix = []
    print('\nKết luận: ' + ('CHƯA DÙNG ĐƯỢC, sửa các dòng [thiếu] ở trên.' if hard else
          'cần chạy lại với --fix.' if need_fix else 'dùng được.'))
    sys.exit(1 if hard else 0)


# ---------- vẽ ----------

def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def cmd_render(a):
    need('PIL', 'Pillow')
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    cj, cap = load_cap(a.input)
    st = dict(BASE, **cap['style'])
    W, H, fps, dur = cap['W'], cap['H'], cap['fps'], cap['dur']
    video = cap.get('video') if cap.get('video') and os.path.exists(cap['video']) else None
    overlay = a.overlay or not video
    C, CA, OC, BC = rgb(st['color']), rgb(st['active']), rgb(st['outline']), rgb(st['box_color'])
    unit = min(W, H * 9 / 16)
    fsize = int(unit * st['size']); ksize = int(fsize * st['key_scale'])
    fontp = st['font'] if st.get('font') and os.path.isfile(st['font']) else \
        os.path.join(FONTS, 'BeVietnamPro-ExtraBold.ttf' if st['weight'] == 'extrabold' else 'BeVietnamPro-Bold.ttf')
    if st.get('font') and fontp != st['font']: print(f"Không thấy font {st['font']}, dùng Be Vietnam Pro.")
    ty = typo.Typo(cap, st, W, H, dur) if st['mau'] else None
    fcache = {}
    def font(sz):
        if sz not in fcache: fcache[sz] = ImageFont.truetype(fontp, sz)
        return fcache[sz]
    stroke = int(fsize * st['outline_w'])
    bpad = int(fsize * 0.16) if st['box'] == 'word' else 0
    maxw = int(W * 0.84); gapw = int(fsize * (0.28 + st['bounce'] * 0.8)) + int(bpad * 1.2)
    show_text = (lambda t: t.upper()) if st['upper'] else (lambda t: t)

    layouts = []
    for sc in ([] if ty else cap['screens']):
        items = []
        for w in sc['words']:
            sz = ksize if w.get('k') else fsize
            txt = show_text(w['w']); bb = font(sz).getbbox(txt, stroke_width=stroke)
            items.append(dict(t=txt, sz=sz, wd=bb[2], s=w['s'], e=w['e']))
        total = sum(i['wd'] for i in items) + gapw * (len(items) - 1)
        lines = [items]
        if total > maxw and len(items) > 1:
            best = None
            for k in range(1, len(items)):
                l1 = sum(i['wd'] for i in items[:k]) + gapw * (k - 1); l2 = total - l1 - gapw
                sc_ = max(l1, l2) + (0 if l1 <= l2 else 1) - (fsize * 3 if items[k - 1]['t'][-1:] in ',;:.' else 0)
                if best is None or sc_ < best[0]: best = (sc_, k)
            lines = [items[:best[1]], items[best[1]:]]
        y = 0; rows = []
        for ln in lines:
            hmax = max(i['sz'] for i in ln); lw = sum(i['wd'] for i in ln) + gapw * (len(ln) - 1)
            x = (W - lw) // 2
            rows.append(dict(x0=x, x1=x + lw, top=y, bot=y + int(hmax * 1.22)))
            for i in ln:
                i['x'] = x; i['base'] = y + hmax; x += i['wd'] + gapw
            y += int(hmax * 1.22)
        layouts.append(dict(items=items, rows=rows, h=y, s=items[0]['s'], e=items[-1]['e']))
    for i, L in enumerate(layouts):
        nxt = layouts[i + 1]['s'] if i + 1 < len(layouts) else dur
        L['show'] = (max(0, L['s'] - 0.05), min(nxt, L['e'] + 0.6))
    strip_h = int(max(L['h'] for L in layouts) + fsize * 1.4) if layouts else 10
    strip_h += strip_h % 2
    y0 = max(0, min(H - strip_h, int(H * st['pos'] - strip_h / 2)))
    rad = int(fsize * 0.22)
    if ty: layouts, strip_h, y0 = ty.blocks, ty.strip_h, ty.y0

    def draw_state(L, t):
        top = (strip_h - L['h']) // 2
        img = Image.new('RGBA', (W, strip_h), (0, 0, 0, 0))
        if st['box'] == 'line':
            bd = ImageDraw.Draw(img); px = int(fsize * 0.35)
            for r in L['rows']:
                bd.rounded_rectangle((r['x0'] - px, top + r['top'] - int(fsize * 0.05), r['x1'] + px, top + r['bot']),
                                     radius=rad, fill=BC + (int(255 * st['box_alpha']),))
        txt = Image.new('RGBA', (W, strip_h), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
        boxes = Image.new('RGBA', (W, strip_h), (0, 0, 0, 0)); bx = ImageDraw.Draw(boxes)
        for it in L['items']:
            s = it['s']; prog = min(1.0, max(0.0, (t - s) / 0.08))
            active = s <= t < max(it['e'], s + 0.12)
            alpha = st['dim'] + (1 - st['dim']) * prog
            col = CA if active else C
            sz = it['sz']
            if st['bounce'] and active:
                ph = (t - s) / 0.18
                if ph < 1: sz = int(sz * (1 + st['bounce'] * (1 - abs(2 * ph - 1))))
            f = font(sz); wd = f.getbbox(it['t'], stroke_width=stroke)[2]
            x = it['x'] + (it['wd'] - wd) // 2; yb = top + it['base'] + (sz - it['sz']) // 2
            if st['box'] == 'word' and active:
                a0, a1 = f.getbbox('ÂĐg', anchor='ls')[1], f.getbbox('g', anchor='ls')[3]
                bx.rounded_rectangle((x - bpad, yb + a0 - bpad // 2, x + wd + bpad, yb + a1 + bpad // 2), radius=rad,
                                     fill=BC + (int(255 * st['box_alpha'] * min(1, (t - s) / 0.06 + 0.3)),))
            d.text((x, yb), it['t'], font=f, anchor='ls', fill=col + (int(255 * alpha),),
                   stroke_width=stroke, stroke_fill=OC + (int(255 * alpha),))
        if st['shadow']:
            sh = Image.new('RGBA', (W, strip_h), (0, 0, 0, 0))
            src = Image.alpha_composite(boxes, txt) if st['box'] == 'word' else txt
            sh.putalpha(src.split()[3].point(lambda v: int(v * 0.55)))
            sh = sh.filter(ImageFilter.GaussianBlur(max(2, fsize // 14)))
            img.alpha_composite(sh, (0, max(1, fsize // 22)))
        img.alpha_composite(boxes); img.alpha_composite(txt)
        return img

    blank = bytes(W * strip_h * 4)
    nfr = int(round(dur * fps))
    base = base_of(a.input)
    ext = '.mov' if overlay else '.mp4'
    out, n = base + '_caption' + ext, 2
    while os.path.exists(out): out = f'{base}_caption{n}{ext}'; n += 1
    raw = ['-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{strip_h}', '-r', f'{fps:.6f}', '-i', '-']
    toi = None
    if ty and st['nen_toi'] > 0:                                 # lớp phủ tối nằm giữa video và chữ
        toi = tempfile.NamedTemporaryFile(suffix='.png', delete=False); toi.close()
        typo.nen_toi(W, H, st['pos'], min(1.0, st['nen_toi'])).save(toi.name)
        raw += ['-loop', '1', '-framerate', f'{fps:.6f}', '-i', toi.name]
    if overlay:
        lop = '[bg][1:v]overlay=format=auto:shortest=0[b2];[b2]' if toi else '[bg]'
        cmd = ['ffmpeg', '-v', 'error', '-y', *raw, '-filter_complex',
               f'color=c=black@0:s={W}x{H}:r={fps:.6f},format=rgba[bg];{lop}[0:v]overlay=0:{y0}:format=auto,format=yuva444p10le',
               '-t', f'{dur:.3f}', '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', out]
    else:
        lop = '[v0][2:v]overlay=format=auto[b2];[b2]' if toi else '[v0]'
        cmd = ['ffmpeg', '-v', 'error', '-y', '-i', video, *raw, '-filter_complex',
               f'[0:v]format=yuv420p[v0];{lop}[1:v]overlay=0:{y0}:format=auto:shortest=1,format=yuv420p[v]',
               '-map', '[v]', '-map', '0:a?', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium',
               '-c:a', 'copy', '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cache = {}; li = 0
    for fr in range(nfr):
        t = fr / fps
        while li < len(layouts) and t >= layouts[li]['show'][1]: li += 1
        L = layouts[li] if li < len(layouts) and layouts[li]['show'][0] <= t else None
        if L is None:
            p.stdin.write(blank); continue
        if ty:
            key = (li,) + ty.tien(L, t)
            if key not in cache:
                if len(cache) > 60: cache.clear()
                cache[key] = ty.ve(L, key[1:]).tobytes()
            p.stdin.write(cache[key]); continue
        # khung chỉ đổi lúc chữ đang sáng dần / đang nảy / đổi chữ đang nói: còn lại dùng lại
        key = (li,) + tuple((round(min(1, max(0, (t - it['s']) / 0.08)), 2), it['s'] <= t < max(it['e'], it['s'] + 0.12))
                            for it in L['items'])
        if st['bounce'] and any(it['s'] <= t < it['s'] + 0.18 for it in L['items']): key += (fr,)
        if key not in cache:
            if len(cache) > 400: cache.clear()
            cache[key] = draw_state(L, t).tobytes()
        p.stdin.write(cache[key])
    p.stdin.close()
    hong = p.wait() != 0
    if toi: os.unlink(toi.name)
    if hong: sys.exit('ffmpeg lỗi khi xuất.')
    ob = base_of(out)
    with open(ob + '.srt', 'w', encoding='utf-8') as f:
        for i, L in enumerate(layouts, 1):
            f.write(f"{i}\n{ts(L['show'][0])} --> {ts(L['show'][1])}\n{' '.join(show_text(w['w']) for w in cap['screens'][i - 1]['words'])}\n\n")
    words = [{'w': w['w'], 's': w['s'], 'e': w['e']} for sc in cap['screens'] for w in sc['words']]
    json.dump(words, open(ob + '.words.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'Xong: {out}\nPhụ đề chia màn: {ob}.srt\nLời đã sửa cho bước sau (FX Pack): {ob}.words.json')
    if overlay and video is None:
        print('Không có video: đây là lớp phụ đề nền trong suốt (ProRes 4444), kéo đè lên video trong CapCut / Premiere.')


def cmd_mau(a):
    need('PIL', 'Pillow')
    from PIL import Image
    cj, cap = load_cap(a.input); W, H = cap['W'], cap['H']
    if a.nhom and a.nhom not in typo.NHOM: sys.exit(f'nhom: {", ".join(typo.NHOM)}')
    st = dict(BASE, **cap['style'])
    if not st['mau']: st = dict(BASE, **PRESETS['ro-net'], pos=st['pos'])     # đang là phụ đề thường: thử với cỡ mặc định của mẫu
    n = len(cap['screens'])
    if a.man and not 1 <= a.man <= n: sys.exit(f'man: 1 đến {n}')
    # câu để thử: 4-6 chữ, có từ khoá thì càng tốt
    i = a.man - 1 if a.man else min(range(n), key=lambda j: (abs(len(cap['screens'][j]['words']) - 5)
                                    - .5 * any(w.get('k') for w in cap['screens'][j]['words']), j))
    khung = Image.new('RGB', (W, H), (40, 40, 44)); video = cap.get('video')
    if video and os.path.exists(video):
        ws = cap['screens'][i]['words']; r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f"{(ws[0]['s'] + ws[-1]['e']) / 2:.2f}", '-i', video,
                            '-frames:v', '1', '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
        if len(r.stdout) == W * H * 3: khung = Image.frombytes('RGB', (W, H), r.stdout)
    out = base_of(a.input) + '.mau.png'
    typo.anh_thu(cap, st, khung, a.nhom, i).save(out)
    print(f'Ảnh thử: {out} (màn {i + 1}). Chọn bằng số hoặc tên:')
    for j, m in enumerate(typo.MAU_CHU, 1):
        if not a.nhom or m[1] == a.nhom: print(f'  {j:2d}. {m[0]:11s} {m[1]:11s} {m[7]}')
    print('Trộn mỗi màn một mẫu: ' + ', '.join('tron-' + n for n, ds in typo.NHOM.items() if len(ds) > 1))


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest='cmd', required=True)
p1 = sub.add_parser('plan'); p1.add_argument('input', nargs='?'); p1.add_argument('--srt')
p1.add_argument('--style'); p1.add_argument('--set', nargs='*'); p1.add_argument('--size', default='1080x1920')
p2 = sub.add_parser('style'); p2.add_argument('input'); p2.add_argument('--style'); p2.add_argument('--set', nargs='*')
p2.add_argument('--save')
sub.add_parser('styles')
pd = sub.add_parser('doctor'); pd.add_argument('--fix', action='store_true')
p4 = sub.add_parser('mau'); p4.add_argument('input'); p4.add_argument('--nhom'); p4.add_argument('--man', type=int)
p3 = sub.add_parser('render'); p3.add_argument('input'); p3.add_argument('--overlay', action='store_true')
a = ap.parse_args()
dict(plan=cmd_plan, style=cmd_style, styles=cmd_styles, render=cmd_render, mau=cmd_mau, doctor=cmd_doctor)[a.cmd](a)
