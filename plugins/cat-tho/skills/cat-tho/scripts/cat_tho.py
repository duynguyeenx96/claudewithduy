#!/usr/bin/env python3
"""Cắt thô video người nói: bỏ khoảng lặng, đề xuất chỗ nói vấp / nói lại / tiếng đệm để người dùng duyệt, rồi xuất 1 lần.

  python3 cat_tho.py plan   <video> [--gap 0.55]
      -> <video>.words.json (nếu chưa có, bằng words.py), <tên>.cattho.json (kế hoạch), in danh sách đề xuất
  python3 cat_tho.py render <video> [--cut c1,c3,...] [--cut-range 12.3-14.0 ...] [--out <file>]
      -> <tên>_cat.mp4 + <tên>_cat.words.json + <tên>_cat.lines.json (thời gian đã dời theo bản cắt, FX Pack dùng lại được)

Quy tắc cắt khoảng lặng chuyển từ cut-silences.mjs của Herk Edit Kit (MIT, (c) 2026 Nate Herk).
Phần dò lỗi viết lại cho tiếng Việt (dấu, từ láy, tiếng đệm).
"""
import argparse, json, os, re, shutil, subprocess, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))

# Từ láy / lặp có chủ ý: lặp liền 2 lần là bình thường, không coi là vấp.
LAY = {'từ', 'dần', 'thôi', 'đi', 'nhanh', 'chậm', 'cứ', 'rất', 'nhiều', 'mãi', 'xa', 'gần', 'vừa', 'lâu', 'đều', 'ừ',
       'vâng', 'dạ', 'có', 'không', 'nhé', 'à', 'hả', 'nào', 'sao', 'ha', 'hi', 'haha', 'yeah', 'no', 'very', 'so'}
DEM = {'ừm', 'ờm', 'ờ', 'ơ', 'à', 'ừ', 'ưm', 'hừm', 'um', 'uh', 'uhm', 'hmm', 'erm', 'ah'}  # tiếng đệm khi đứng riêng
STOP = set('là và thì mà của có cho với này kia đó những các một được để không cũng như khi rồi thôi nhé nha ạ à '
           'mình bạn các_bạn em anh chị nó họ ta tôi ở trong ra vào lên xuống đã đang sẽ rất lắm hơn nhất '
           'a an and the to of is it in on for you that this'.split())


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def norm(t):
    """chữ thường, bỏ dấu câu nhưng GIỮ dấu tiếng Việt (mọi chữ cái Unicode)."""
    t = unicodedata.normalize('NFC', (t or '').lower())
    return ''.join(c for c in t if unicodedata.category(c)[0] in 'LN')


def probe(video):
    r = run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,color_transfer:format=duration',
             '-of', 'json', video])
    if r.returncode:
        sys.exit(f'✗ Không đọc được video: {r.stderr.strip()[:200]}')
    j = json.loads(r.stdout)
    st = j.get('streams', [])
    v = next((s for s in st if s.get('codec_type') == 'video'), None)
    a = next((s for s in st if s.get('codec_type') == 'audio'), None)
    return {'duration': float(j['format']['duration']), 'has_video': bool(v), 'has_audio': bool(a),
            'w': (v or {}).get('width'), 'h': (v or {}).get('height'), 'transfer': (v or {}).get('color_transfer', '')}


def base_of(video):
    return os.path.splitext(video)[0]


def load_words(video):
    p = base_of(video) + '.words.json'
    if not os.path.exists(p):
        print('Đang nghe lời thoại (lần đầu có thể cài trình nhận giọng, ~1 phút)...', flush=True)
        r = subprocess.run([sys.executable, os.path.join(HERE, 'words.py'), video])
        if r.returncode or not os.path.exists(p):
            sys.exit('✗ Không lấy được lời thoại.')
    w = json.load(open(p, encoding='utf-8'))
    return [x for x in w if x.get('w', '').strip() and x['e'] > x['s']]


# ---------------- khoảng lặng (theo cut-silences.mjs) ----------------
def silence_deletes(words, duration, gap=0.55, head=0.22, tail=0.34):
    out = []
    if words[0]['s'] - head > 0:
        out.append((0.0, words[0]['s'] - head, 'đầu video'))
    if duration > words[-1]['e'] + tail:
        out.append((words[-1]['e'] + tail, duration, 'cuối video'))
    for a, b in zip(words, words[1:]):
        g = b['s'] - a['e']
        if g < gap:
            continue
        keep = 0.24 if g >= 2 else 0.20 if re.search(r'[.!?…]$', a['w']) else 0.14
        s, e = a['e'] + keep * 0.55, b['s'] - keep * 0.45
        if e > s:
            out.append((s, e, f'lặng {g:.2f}s'))
    return out


def merge(ranges):
    out = []
    for s, e, *_ in sorted(r for r in ranges if r[1] > r[0]):
        if out and s <= out[-1][1] + 0.02:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out


def complement(dels, duration):
    keep, cur = [], 0.0
    for s, e in dels:
        if s > cur:
            keep.append([cur, s])
        cur = max(cur, e)
    if cur < duration:
        keep.append([cur, duration])
    return [k for k in keep if k[1] - k[0] >= 0.04]


# ---------------- đề xuất lỗi nói ----------------
def text(words, a, b):
    return ' '.join(words[k]['w'] for k in range(a, b + 1))


def ctx(words, a, b, n=6):
    return f"…{text(words, max(0, a - n), max(0, a - 1)) if a else ''} [{text(words, a, b)}] {text(words, b + 1, min(len(words) - 1, b + n)) if b + 1 < len(words) else ''}…"


def candidates(words):
    N = [norm(w['w']) for w in words]
    out = []

    def add(kind, conf, a, b, why, rec='cắt'):
        out.append({'kind': kind, 'conf': conf, 'start': round(words[a]['s'], 2), 'end': round(words[b + 1]['s'] if b + 1 < len(words) else words[b]['e'], 2),
                    'removes': text(words, a, b), 'context': ctx(words, a, b), 'why': why, 'recommend': rec, 'w': [a, b]})

    # 1) tiếng đệm đứng riêng
    for i, t in enumerate(N):
        if t in DEM:
            add('tiếng đệm', 'vừa', i, i, f'"{words[i]["w"]}" đứng riêng', 'cắt' if t not in {'à', 'ừ'} else 'xem')

    # 2) vấp: cụm 1-4 từ lặp ngay sau nó (cắt lần đầu, giữ lần sau)
    i = 0
    while i < len(words):
        hit = False
        for n in (4, 3, 2, 1):
            a, b = N[i:i + n], N[i + n:i + 2 * n]
            if len(b) < n or not all(a) or a != b:
                continue
            if words[i + n]['s'] - words[i + n - 1]['e'] > 1.2:
                continue
            if n == 1 and a[0] in LAY:
                break
            add('vấp', 'cao' if n > 1 else 'vừa', i, i + n - 1, f'lặp "{" ".join(words[k]["w"] for k in range(i, i + n))}"')
            i += n
            hit = True
            break
        if not hit:
            i += 1

    def covered(i):
        return any(c['w'][0] <= i <= c['w'][1] for c in out)

    def phrase_start(i):  # đầu một cụm nói: đầu video, sau dấu câu, hoặc sau chỗ nghỉ
        return i == 0 or re.search(r'[.!?…,;:]$', words[i - 1]['w']) or words[i]['s'] - words[i - 1]['e'] >= 0.25

    # 3) bắt đầu hụt: một cụm mở bằng 2 từ, rồi trong ≤ 8s lại mở bằng đúng 2 từ đó -> phần trước là lần nói hỏng
    #    (vd "Quay xong, đưa cho cựm. Đưa cho Cloth làm. | Quay xong, đưa cho Cloth Edit…").
    #    Không phải lỗi khi phần trước kết thúc bằng dấu phẩy / dấu hỏi, hoặc cụm lặp ≥ 3 lần: đó là câu liệt kê
    #    ("nào là…, nào là…", "không cần…, không cần…") hay tự hỏi tự đáp ("Mình là gì? Mình là…").
    i = 0
    while i < len(words) - 1:
        head = N[i:i + 2]
        if not all(head) or not phrase_start(i) or covered(i):
            i += 1; continue
        reps = [j for j in range(i + 2, len(words) - 1)
                if words[j]['s'] - words[i]['s'] <= 8 and N[j:j + 2] == head and phrase_start(j)]
        if not reps or len(reps) >= 2 and all(re.search(r'[,?]$', words[j - 1]['w']) for j in reps):
            i += 1; continue
        j = reps[-1] if len(reps) <= 2 else reps[0]
        last = words[j - 1]['w']
        if re.search(r'[,?;:]$', last) or len(reps) >= 2 and not re.search(r'[.!…]$', last):
            i += 1; continue
        add('bắt đầu hụt', 'cao', i, j - 1, f'mở "{text(words, i, i + 1)}" rồi nói lại từ đầu: giữ lần sau')
        i = j

    # 4) nói lại cả câu: 2 câu cách nhau ≤ 30s giống nhau (từ có nghĩa) -> bỏ câu trước
    sents, cur = [], []
    for k, w in enumerate(words):
        cur.append(k)
        if re.search(r'[.!?…]$', w['w']) or k == len(words) - 1:
            sents.append(cur); cur = []
    for si, A_ids in enumerate(sents):
        A = {t for t in (N[k] for k in A_ids) if t and t not in STOP}
        if len(A) < 4 or covered(A_ids[0]):
            continue
        for B_ids in sents[si + 1:]:
            if words[B_ids[0]]['s'] - words[A_ids[-1]]['e'] > 30:
                break
            B = {t for t in (N[k] for k in B_ids) if t and t not in STOP}
            if len(B) < 4:
                continue
            sim = max(len(A & B) / len(A | B), len(A & B) / min(len(A), len(B)) * 0.85)
            if sim >= 0.55:
                far = words[B_ids[0]]['s'] - words[A_ids[-1]]['e']
                add('nói lại', 'cao' if sim >= 0.7 else 'vừa', A_ids[0], A_ids[-1],
                    f'giống câu ở {fmt(words[B_ids[0]]["s"])} ({sim:.0%}): giữ bản sau', 'cắt' if far <= 12 else 'xem (cách xa, có thể cố ý nhắc lại)')
                break

    out.sort(key=lambda c: c['start'])
    for k, c in enumerate(out, 1):
        c['id'] = f'c{k}'
    return out


# ---------------- dời thời gian lời theo bản cắt ----------------
def retime(words, dels):
    out = []
    for w in words:
        if any(w['s'] < e and s < w['e'] and (min(e, w['e']) - max(s, w['s'])) > 0.5 * (w['e'] - w['s']) for s, e in dels):
            continue
        def shift(t):
            r = 0.0
            for s, e in dels:
                if e <= t: r += e - s
                elif s < t: r += t - s
            return round(t - r, 2)
        out.append({'w': w['w'], 's': shift(w['s']), 'e': shift(w['e'])})
    return out


def lines_of(words):
    lines, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if nxt is None or nxt['s'] - w['e'] >= 0.45 or w['w'][-1:] in '.?!' or len(cur) >= 16:
            lines.append({'s': cur[0]['s'], 'e': cur[-1]['e'], 'text': ' '.join(x['w'] for x in cur)})
            cur = []
    return lines


def fmt(t):
    return f'{int(t // 60):02d}:{t % 60:05.2f}'


def cmd_plan(a):
    v = os.path.abspath(a.video)
    info = probe(v)
    if not info['has_audio']:
        sys.exit('✗ Video không có tiếng. Cắt thô cần lời thoại: gửi lại file có tiếng.')
    if info['transfer'] in ('arib-std-b67', 'smpte2084'):
        print('⚠ Video quay HDR (iPhone "Video HDR"): màu có thể nhạt khi xuất. Nên tắt HDR khi quay lần sau.')
    words = load_words(v)
    if len(words) < 3:
        sys.exit('✗ Gần như không nghe được lời nào trong video.')
    dels = silence_deletes(words, info['duration'], a.gap)
    cands = candidates(words)
    plan = {'video': v, 'duration': info['duration'], 'gap': a.gap,
            'silence': [[round(s, 3), round(e, 3), why] for s, e, why in dels], 'candidates': cands}
    p = base_of(v) + '.cattho.json'
    json.dump(plan, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sil = sum(e - s for s, e in merge(dels))
    print(f'Video {fmt(info["duration"])}  ·  bỏ khoảng lặng: -{sil:.1f}s ({sil / info["duration"]:.0%})  ·  {len(dels)} chỗ')
    print(f'Đề xuất lỗi nói: {len(cands)}  (chưa cắt, cần duyệt)\n')
    for c in cands:
        print(f'{c["id"]:>4} {c["kind"]:<12} {fmt(c["start"])}-{fmt(c["end"])} ({c["end"] - c["start"]:.1f}s) độ chắc: {c["conf"]:<4} đề xuất: {c["recommend"]}')
        print(f'      bỏ: "{c["removes"]}"   ({c["why"]})')
        print(f'      {c["context"]}')
    print(f'\nKế hoạch: {p}')


def cmd_render(a):
    v = os.path.abspath(a.video)
    p = base_of(v) + '.cattho.json'
    if not os.path.exists(p):
        sys.exit('✗ Chưa có kế hoạch: chạy `plan` trước.')
    plan = json.load(open(p, encoding='utf-8'))
    words = load_words(v)
    info = probe(v)
    pick = {x.strip() for x in (a.cut or '').split(',') if x.strip()}
    by_id = {c['id']: c for c in plan['candidates']}
    bad = pick - set(by_id)
    if bad:
        sys.exit(f'✗ Không có đề xuất: {", ".join(sorted(bad))}')
    extra = []
    for r in a.cut_range or []:
        m = re.fullmatch(r'\s*([\d.]+)\s*-\s*([\d.]+)\s*', r)
        if not m or float(m[2]) <= float(m[1]):
            sys.exit(f'✗ Khoảng cắt sai: {r} (dạng 12.3-14.0, giây trên video gốc)')
        extra.append((float(m[1]), float(m[2]), 'tay'))
    dels = merge([tuple(x) for x in plan['silence']] + [(by_id[i]['start'], by_id[i]['end'], i) for i in pick] + extra)
    keep = complement(dels, info['duration'])
    out = os.path.abspath(a.out or base_of(v) + '_cat.mp4')
    k = 2
    while os.path.exists(out) and not a.out:
        out = base_of(v) + f'_cat{k}.mp4'; k += 1

    # Mỗi đoạn giữ lại: fade tiếng 12 ms ở 2 đầu để chỗ nối không nghe "tách".
    f = []
    for i, (s, e) in enumerate(keep):
        d = e - s
        f.append(f'[0:v]trim=start={s:.3f}:end={e:.3f},setpts=PTS-STARTPTS[v{i}];')
        fa = min(0.012, d / 4)
        f.append(f'[0:a]atrim=start={s:.3f}:end={e:.3f},asetpts=PTS-STARTPTS,afade=t=in:d={fa:.3f},afade=t=out:st={d - fa:.3f}:d={fa:.3f}[a{i}];')
    f.append(''.join(f'[v{i}][a{i}]' for i in range(len(keep))) + f'concat=n={len(keep)}:v=1:a=1[vc][a]')
    w, h = info['w'] or 1080, info['h'] or 1920
    # Một lần xuất, tối đa FullHD (cạnh ngắn 1080), giữ nguyên nếu nhỏ hơn.
    sc = '[vc]scale=w=\'if(lt(iw,ih),min(iw,1080),-2)\':h=\'if(lt(iw,ih),-2,min(ih,1080))\',format=yuv420p[v]' if min(w, h) > 1080 else '[vc]format=yuv420p[v]'
    f.append(';' + sc)
    print(f'Đang xuất {len(keep)} đoạn → {os.path.basename(out)} ...', flush=True)
    r = run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', v, '-filter_complex', ''.join(f), '-map', '[v]', '-map', '[a]',
             '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '12M', '-bufsize', '24M',
             '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out])
    if r.returncode:
        sys.exit(f'✗ ffmpeg lỗi: {r.stderr.strip()[-400:]}')
    nw = retime(words, dels)
    json.dump(nw, open(base_of(out) + '.words.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(lines_of(nw), open(base_of(out) + '.lines.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    nd = probe(out)['duration']
    print(f'✓ {out}\n  {fmt(info["duration"])} → {fmt(nd)}  (bỏ {info["duration"] - nd:.1f}s, {1 - nd / info["duration"]:.0%})'
          f'  ·  đã cắt lỗi nói: {", ".join(sorted(pick, key=lambda x: int(x[1:]))) or "không"}{" + " + str(len(extra)) + " khoảng tay" if extra else ""}')
    print(f'  Lời đã dời thời gian: {base_of(out)}.words.json (FX Pack dùng lại, không cần nghe lại)')


ap = argparse.ArgumentParser()
sp = ap.add_subparsers(dest='cmd', required=True)
p1 = sp.add_parser('plan'); p1.add_argument('video'); p1.add_argument('--gap', type=float, default=0.55)
p2 = sp.add_parser('render'); p2.add_argument('video'); p2.add_argument('--cut', default='')
p2.add_argument('--cut-range', action='append'); p2.add_argument('--out')
a = ap.parse_args()
if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
    sys.exit('✗ Thiếu ffmpeg. Cài: macOS `brew install ffmpeg`, Windows `winget install ffmpeg`, Ubuntu `sudo apt install ffmpeg`.')
{'plan': cmd_plan, 'render': cmd_render}[a.cmd](a)
