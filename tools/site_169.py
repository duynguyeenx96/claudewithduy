#!/usr/bin/env python3
"""Video 16:9 cho trang module trên site (bố cục của các video FX Pack): nền kem, bên trái tên gói và danh sách
hiệu ứng (hiệu ứng đang chạy tô cam, cái đã qua mờ đi), giữa là clip dọc 9:16, bên phải chữ lớn + mô tả + ô lệnh cài.

  PY tools/site_169.py config.json

config.json:
{"video": "da-dung_9x16.mp4", "out": "fx-pack-2.mp4",
 "title": "FX PACK 2", "subtitle": "Mẫu HyperFrames, chữ tiếng Việt",
 "big": "MIỄN PHÍ", "desc": ["13 hiệu ứng cho video người nói", "Caption, số liệu, thanh tên, CTA"],
 "cmd": "/plugin install fx-pack-2@claudewithduy", "note": "Cài trong Claude Code, gõ /fx2 là dùng.",
 "items": [{"name": "Số đếm tăng", "start": 15.3, "end": 17.3}, ...],   # giờ trên video dọc
 "offset": 0.3,                                                         # video dọc có đoạn flicker đầu thì cộng vào
 "speed": 1.1}                                                          # video dọc đã tăng tốc: mốc items ghi theo bản gốc, tự chia
"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, 'plugins/fx-pack-1/skills/effects/fonts')
F = lambda name, size: ImageFont.truetype(os.path.join(FONTS, name), size)
W, H = 1280, 720
CREAM, INK, GREY, ORANGE, MUTED = (244, 242, 231), (24, 24, 22), (178, 175, 164), (217, 83, 30), (95, 92, 84)
VX, VW = 427, 405


def ui_font(size, weight=600):
    f = F('Inter.ttf', size)
    try: f.set_variation_by_axes([min(32, max(14, size)), weight])
    except Exception: pass
    return f


def panel(c, cur):
    im = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(im)
    d.text((54, 66), c['title'], font=F('Anton-Regular.ttf', 32), fill=INK, anchor='ls')
    d.text((54, 87), c.get('subtitle', ''), font=ui_font(17, 600), fill=MUTED, anchor='lm')
    d.line([(54, 113), (387, 113)], fill=(205, 202, 190), width=2)
    items = c['items']; n = len(items)
    step = min(42, (690 - 147) / max(1, n)); fsz = 19 if step >= 38 else 17
    for i, it in enumerate(items):
        y = 147 + i * step
        if i == cur:
            d.rounded_rectangle([44, y - 17, 387, y + 18], 6, fill=ORANGE)
            col_n = col_t = (255, 255, 255); w = 700
        else:
            col_n = GREY if (cur >= 0 and i < cur) else (130, 127, 118)
            col_t = GREY if (cur >= 0 and i < cur) else INK; w = 500
        d.text((55, y), f'{i + 1:02d}', font=ui_font(fsz, 500 if i != cur else 700), fill=col_n, anchor='lm')
        d.text((100, y), it['name'], font=ui_font(fsz, w), fill=col_t, anchor='lm')
    rx = 879
    d.text((rx, 54), c.get('site', 'claudewithduy.io.vn'), font=ui_font(15, 500), fill=MUTED, anchor='lm')
    d.text((rx, 226), c['big'], font=F('Anton-Regular.ttf', 66), fill=INK, anchor='ls')
    for k, line in enumerate(c.get('desc', [])):
        d.text((rx, 254 + k * 27), line, font=ui_font(18, 500), fill=MUTED, anchor='lm')
    if c.get('cmd'):
        f = ui_font(16, 500); tw = d.textlength(c['cmd'], font=f)
        bw = max(355, tw + 40)
        d.rounded_rectangle([rx, 400, rx + bw, 466], 8, fill=(21, 22, 21))
        d.text((rx + 19, 433), c['cmd'], font=f, fill=(245, 245, 240), anchor='lm')
    if c.get('note'):
        d.text((rx, 494), c['note'], font=ui_font(16, 500), fill=MUTED, anchor='lm')
    return im


def main():
    c = json.load(open(sys.argv[1], encoding='utf8'))
    tmp = tempfile.mkdtemp(); off = float(c.get('offset', 0)); sp = float(c.get('speed', 1))
    panel(c, -1).save(f'{tmp}/p_none.png')
    for i in range(len(c['items'])): panel(c, i).save(f'{tmp}/p{i}.png')
    # trạng thái theo thời gian: hiệu ứng đang chạy tô cam; giữa hai hiệu ứng giữ cái vừa xong
    order = sorted(range(len(c['items'])), key=lambda i: c['items'][i]['start'])
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', c['video']]))
    spans = []
    for k, i in enumerate(order):
        a = c['items'][i]['start'] / sp + off
        b = (c['items'][order[k + 1]]['start'] / sp + off) if k + 1 < len(order) else dur
        spans.append((i, a, b))
    inputs = ['-t', str(dur), '-loop', '1', '-i', f'{tmp}/p_none.png']
    for i, _, _ in spans: inputs += ['-t', str(dur), '-loop', '1', '-i', f'{tmp}/p{i}.png']
    vid = len(spans) + 1
    inputs += ['-i', c['video']]
    fc, last = '', '[0:v]'
    for k, (i, a, b) in enumerate(spans):
        fc += f"{last}[{k + 1}:v]overlay=0:0:enable='between(t,{a:.3f},{b:.3f})'[b{k}];"; last = f'[b{k}]'
    fc += f'[{vid}:v]scale={VW}:{H}:force_original_aspect_ratio=increase,crop={VW}:{H}[v];{last}[v]overlay={VX}:0,format=yuv420p[out]'
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', fc, '-map', '[out]', '-map', f'{vid}:a?',
                           '-t', str(dur), '-r', '30', '-c:v', 'libx264', '-crf', '20', '-preset', 'medium',
                           '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', c['out']])
    print('xong:', c['out'])


if __name__ == '__main__':
    main()
