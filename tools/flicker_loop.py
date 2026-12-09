#!/usr/bin/env python3
"""Vòng lặp ghế trống: ghế trống -> người flicker hiện ra -> nói -> flicker biến mất -> ghế trống.

Khung cuối = khung đầu (ghế trống) nên reel lặp lại liền mạch.

  PY tools/flicker_loop.py in.mp4 out.mp4 [--mode nhanh|cham] [--plate khong-nguoi.mp4] [--sfx | --sfx-file tieng.wav]

--mode nhanh (mặc định): flicker ~0.7s chạy đè lên mấy khung đầu/cuối của video, tiếng chỉ lùi 0.3s.
--mode cham: cho clip nói ngay từ giây đầu (vd QUAY-07). Nháy vẫn nhanh như chế độ nhanh, nhưng chèn TRƯỚC video
  trên khung đầu đóng băng, rồi giữ đóng băng thêm --settle giây (mặc định 0.3) mới chạy video và tiếng.
  Đoạn kết: khung cuối đóng băng, nháy biến mất. "Chậm" là đóng băng lâu hơn, KHÔNG phải nháy chậm.

PY = plugins/fx-pack-1/skills/effects/.venv/bin/python (cần cv2, numpy).
Plate (clip ghế trống) được căn theo góc máy của video bằng homography trên phần nền,
nên quay plate lệch máy một chút vẫn khớp.
"""
import argparse, os, subprocess, json
import numpy as np
import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_PLATE = os.path.expanduser('~/Documents/CapCut/Results/khong-nguoi.mp4')
SFX = os.path.join(ROOT, 'plugins/fx-pack-1/skills/effects/sfx')

# 0 = ghế trống, 1 = người, 2 = người + glitch (tách màu, xé ngang, sáng chói); (trạng thái, số khung)
FAST_PAT = [0, 2, 0, 0, 1, 0, 2, 1, 0, 0, 2, 1, 1, 0, 2, 1, 1, 2, 1, 1]
# --blink gap: mỗi lần nháy 1 khung, cả đoạn 0.5s (QUAY-07); dùng với --settle 0 là nháy xong nói luôn
FASTER_PAT = [0, 2, 0, 1, 0, 2, 0, 1, 2, 0, 1, 2, 0, 2, 1]


def probe(path):
    out = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                   'stream=width,height,r_frame_rate,nb_frames:format=duration', '-of', 'json', path])
    j = json.loads(out); s = j['streams'][0]
    n, d = map(int, s['r_frame_rate'].split('/'))
    return s['width'], s['height'], n / d, float(j['format']['duration'])


def read_frames(path, w, h, start=0.0, dur=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(start), '-i', path]
    if dur: cmd += ['-t', str(dur)]
    cmd += ['-vf', f'scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
    raw = subprocess.check_output(cmd)
    return list(np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3))


def align(plate, ref):
    """Co giãn + dịch plate cho khớp góc máy của ref: dò tỉ lệ, khớp mẫu cạnh (đèn, pegboard, đèn tường)."""
    H0, W0 = ref.shape[:2]; k = 540 / W0
    pl, rf = cv2.resize(plate, (540, int(H0 * k))), cv2.resize(ref, (540, int(H0 * k)))
    h, w = rf.shape[:2]
    def edge(im):
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
        return cv2.GaussianBlur(np.abs(cv2.Sobel(g, -1, 1, 0)) + np.abs(cv2.Sobel(g, -1, 0, 1)), (5, 5), 0)
    regs = [(int(w * .66), int(h * .14), int(w * .98), int(h * .42)), (0, int(h * .2), int(w * .25), int(h * .42))]
    tm = [(edge(rf[y0:y1, x0:x1]), x0, y0) for x0, y0, x1, y1 in regs]
    best = None
    for s in np.arange(0.85, 1.25, 0.01):
        pe = edge(cv2.resize(pl, None, fx=s, fy=s)); tot, locs = 0, []
        for t, x0, y0 in tm:
            if pe.shape[0] < t.shape[0] or pe.shape[1] < t.shape[1]: continue
            _, mv, _, ml = cv2.minMaxLoc(cv2.matchTemplate(pe, t, cv2.TM_CCOEFF_NORMED))
            tot += mv; locs.append((ml[0] - x0, ml[1] - y0))
        if locs and (best is None or tot > best[0]): best = (tot, s, locs)
    tot, s, locs = best
    dx = -np.mean([l[0] for l in locs]) / k; dy = -np.mean([l[1] for l in locs]) / k
    print(f'căn plate: x{s:.2f}, dịch ({dx:.0f}, {dy:.0f}) px, điểm khớp {tot / len(locs):.2f}')
    return np.float32([[s, 0, dx], [0, s, dy], [0, 0, 1]])


def color_match(plate, ref):
    """Khớp trung bình/độ lệch màu (LAB) của plate theo phần nền của video."""
    h, w = ref.shape[:2]
    sel = np.zeros((h, w), bool); sel[:int(h * .14)] = True
    a = cv2.cvtColor(plate, cv2.COLOR_BGR2LAB).astype(np.float32)
    b = cv2.cvtColor(ref, cv2.COLOR_BGR2LAB).astype(np.float32)
    ma, sa = a[sel].mean(0), a[sel].std(0) + 1e-3
    mb, sb = b[sel].mean(0), b[sel].std(0) + 1e-3
    return lambda f: cv2.cvtColor(np.clip((cv2.cvtColor(f, cv2.COLOR_BGR2LAB).astype(np.float32) - ma) * (sb / sa) + mb, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def glitch(img, rng):
    h, w = img.shape[:2]
    out = img.copy()
    s = int(w * rng.uniform(.012, .025))
    out[:, :, 2] = np.roll(img[:, :, 2], s, 1)   # đỏ lệch phải
    out[:, :, 0] = np.roll(img[:, :, 0], -s, 1)  # lam lệch trái
    for _ in range(rng.integers(3, 7)):          # xé vài dải ngang
        y = rng.integers(0, h - 40); bh = rng.integers(12, int(h * .06))
        out[y:y + bh] = np.roll(out[y:y + bh], int(rng.uniform(-.08, .08) * w), 1)
    return cv2.convertScaleAbs(out, alpha=1.15, beta=18)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src'); ap.add_argument('out')
    ap.add_argument('--plate', default=DEF_PLATE)
    ap.add_argument('--mode', choices=['nhanh', 'cham'], default='nhanh')
    ap.add_argument('--hold', type=float, default=None, help='giây ghế trống giữ ở đầu và cuối')
    ap.add_argument('--settle', type=float, default=0.3, help='(cham) giây giữ đóng băng sau khi nháy xong, trước khi nói')
    ap.add_argument('--sfx', action='store_true', help='thêm tiếng glitch nhỏ lúc flicker hiện ra (đầu video)')
    ap.add_argument('--sfx-out', action='store_true', help='thêm cả tiếng glitch lúc flicker biến mất (cuối video), mặc định tắt')
    ap.add_argument('--sfx-file', default=None, help='file tiếng riêng cho flicker (vd Display Digits 3.wav): cắt --sfx-cut giây đầu rồi tăng tốc cho vừa đúng đoạn nháy, đặt ở cả lúc hiện ra và lúc biến mất')
    ap.add_argument('--typing', action='store_true', help='dùng typing-01 của fx-pack-1 làm tiếng nháy (user duyệt 2026-12-09), tự kéo vừa đoạn nháy')
    ap.add_argument('--sfx-cut', type=float, default=1.0, help='số giây đầu của --sfx-file được dùng (mặc định 1.0)')
    ap.add_argument('--sfx-vol', type=float, default=0.35)
    ap.add_argument('--blink', choices=['nhanh', 'gap'], default='nhanh', help='nhịp nháy: nhanh ~0.7s, gap 0.5s (1 khung mỗi lần)')
    ap.add_argument('--crf', default='18')
    a = ap.parse_args()
    if a.typing: a.sfx_file, a.sfx_cut = os.path.join(SFX, 'typing-01.m4a'), 0.3

    W, Hh, fps, dur = probe(a.src)
    fast = a.mode == 'nhanh'
    if a.hold is None: a.hold = 0.3
    pat = FASTER_PAT if a.blink == 'gap' else FAST_PAT
    n = len(pat); hold = round(a.hold * fps); settle = 0 if fast else round(a.settle * fps)
    L = n + settle                                   # số khung người cần (đang flicker + ngồi yên)
    head = read_frames(a.src, W, Hh, 0, 1.0)
    tail = read_frames(a.src, W, Hh, max(0, dur - 1.0))
    plates = read_frames(a.plate, W, Hh, 0.5, (n + hold) / fps + 0.1)
    plates_t = read_frames(a.plate, W, Hh, 2.5, (n + hold) / fps + 0.1)

    if fast:  # flicker đè lên chính các khung đầu/cuối của video
        pre, post = head[:n], tail[-n:]
    else:     # giữ yên khung đầu / khung cuối (phát đi phát lại vài khung đầu làm miệng mấp máy lặp lại, nhìn rất giả)
        pre = [head[0]] * L
        post = [tail[-1]] * L

    H = align(plates[len(plates) // 2], head[0])
    warp = lambda f: cv2.warpPerspective(f, H, (W, Hh), borderMode=cv2.BORDER_REPLICATE)
    cm = color_match(warp(plates[0]), head[0])
    fix = lambda f: cm(warp(f))
    rng = np.random.default_rng(7)

    def flick(frames, pt, pl):
        return [pl[i] if p == 0 else (f if p == 1 else glitch(f, rng)) for i, (f, p) in enumerate(zip(frames, pt))]

    pin = [fix(f) for f in plates[:n + hold]]
    pout = [fix(f) for f in plates_t[:n + hold]]
    intro = pin[:hold] + flick(pre[:n], pat, pin[hold:]) + pre[n:]
    outro = post[:settle] + flick(post[settle:], pat[::-1], pout[:n]) + pout[n:n + hold]

    tmp = os.path.splitext(a.out)[0]
    def write(frames, path):
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{Hh}',
                              '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', path],
                             stdin=subprocess.PIPE)
        for f in frames: p.stdin.write(np.ascontiguousarray(f).tobytes())
        p.stdin.close(); p.wait()
    write(intro, tmp + '_in.mp4'); write(outro, tmp + '_out.mp4')

    # nhanh: [đoạn mở][video bỏ n khung đầu/cuối][đoạn kết], tiếng lùi 'hold'
    # chậm:  [đoạn mở][toàn bộ video][đoạn kết], tiếng lùi bằng cả đoạn mở nên câu đầu chỉ bắt đầu khi người đã hiện hẳn
    d_in, d_out = len(intro) / fps, len(outro) / fps
    if fast:
        mid = f'[1:v]trim=start={n / fps}:end={dur - n / fps},setpts=PTS-STARTPTS[mid];'
        a_in, a_out = hold / fps, hold / fps
    else:
        mid = '[1:v]null[mid];'
        a_in, a_out = d_in, d_out
    fc = (mid + f'[0:v][mid][2:v]concat=n=3:v=1:a=0,fps={fps},format=yuv420p[v];'
          f'[1:a]adelay={int(a_in * 1000)}:all=1,apad=pad_dur={a_out}[a0]')
    inputs = ['-i', tmp + '_in.mp4', '-i', a.src, '-i', tmp + '_out.mp4']
    amap = '[a0]'
    if a.sfx_file:   # tiếng nháy vừa khít đoạn nháy: n khung, bắt đầu sau 'hold' (mở) / sau 'settle' (kết)
        fl = n / fps; tempo = a.sfx_cut / fl
        chain = []
        while tempo > 2.0: chain.append('atempo=2.0'); tempo /= 2.0
        while tempo < 0.5: chain.append('atempo=0.5'); tempo /= 0.5   # tiếng ngắn (typing-01 0.3s) kéo chậm cho vừa
        chain.append(f'atempo={tempo:.4f}')
        t1 = hold / fps; t2 = (hold / fps + dur - n / fps) if fast else (d_in + dur + settle / fps)
        inputs += ['-i', a.sfx_file]
        fc += (f';[3:a]atrim=0:{a.sfx_cut},asetpts=PTS-STARTPTS,{",".join(chain)},afade=t=in:d=0.02,afade=t=out:st={fl - 0.06:.3f}:d=0.06,'
               f'volume={a.sfx_vol},asplit=2[f1][f2];[f1]adelay={int(t1 * 1000)}:all=1[s0];[f2]adelay={int(t2 * 1000)}:all=1[s1];'
               f'[a0][s0][s1]amix=inputs=3:duration=first:normalize=0[am]')
        amap = '[am]'
    elif a.sfx or a.sfx_out:
        t1 = hold / fps; t2 = (hold / fps + dur - n / fps) if fast else (d_in + dur + settle / fps)
        cues = ([('glitch-01', t1)] if a.sfx else []) + ([('glitch-02', t2)] if a.sfx_out else [])
        labels = ''
        for k, (name, t) in enumerate(cues):
            inputs += ['-i', os.path.join(SFX, name + '.m4a')]
            fc += f';[{3 + k}:a]volume=0.35,adelay={int(t * 1000)}:all=1[s{k}]'; labels += f'[s{k}]'
        fc += f';[a0]{labels}amix=inputs={1 + len(cues)}:duration=first:normalize=0[am]'
        amap = '[am]'
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', fc, '-map', '[v]', '-map', amap,
                           '-c:v', 'libx264', '-crf', a.crf, '-preset', 'medium', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', a.out])
    for s in ('_in', '_out'): os.remove(tmp + s + '.mp4')
    print('xong:', a.out)


if __name__ == '__main__':
    main()
