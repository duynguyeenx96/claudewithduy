#!/usr/bin/env python3
"""Hook mở video + màu da, chạy trên video NỀN (trước khi chồng hiệu ứng/chữ):
  - màu (công thức chốt 2026-12-09, dùng cho mọi video): bão hoà chung +5%, giảm bão hoà dải sắc da (canh 18°) 15%,
    không tăng tương phản, không làm ấm (cả video)
  - flash chụp ảnh ở --flash giây (trắng loá tắt dần 0.3s)
  - ngay sau đó zoom nhẹ ~1.18x bám theo mặt ("locked on" không có khung), nhả mềm ở --release a,b

  PY tools/hook_open.py in.mp4 out.mp4 --flash 1.04 --release 1.55,1.85 [--zoom 1.18] [--sat -0.15] [--speed 1.1]

Tiếng giữ nguyên. Tiếng flash máy ảnh thêm ở khâu trộn (tools/mix_sfx.py, cue [file, giây, âm lượng, 0.12, 0.62, 1.2]:
cắt lấy đoạn nghe rõ, tăng tốc 1.2x, đặt sao cho tiếng to nhất trùng khung loá). --speed: tăng tốc cả hình + tiếng (giữ cao độ) sau khi xử lý,
mốc --flash/--release vẫn tính theo video gốc.
PY = plugins/fx-pack-1/skills/effects/.venv/bin/python
"""
import argparse, os, subprocess, json
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YUNET = os.path.join(ROOT, 'plugins/fx-pack-1/skills/effects/models/yunet.onnx')


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = clamp(x); return x * x * (3 - 2 * x)


def grade(f, sat, gsat=0.05, hue=18, width=24):
    # 2026-12-09: bản cũ (bão hoà chung +10, cam -12 canh 30°, tương phản 1.03) làm da ngả vàng so với bản gốc,
    # vì da thật nằm ở sắc ~16-20° nên chỉ được giảm ~4%. Giờ canh đúng sắc da, bão hoà chung +5, không tăng tương phản.
    hls = cv2.cvtColor(f, cv2.COLOR_BGR2HLS).astype(np.float32)
    w = np.clip(1 - np.abs(hls[..., 0] * 2 - hue) / width, 0, 1)
    hls[..., 2] *= (1 + gsat) * (1 + sat * w)
    return cv2.cvtColor(hls.clip(0, 255).astype(np.uint8), cv2.COLOR_HLS2BGR)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src'); ap.add_argument('out')
    ap.add_argument('--flash', type=float, required=True)
    ap.add_argument('--release', required=True, help='a,b: bắt đầu nhả zoom, nhả xong')
    ap.add_argument('--zoom', type=float, default=1.18)
    ap.add_argument('--sat', type=float, default=-0.15)
    ap.add_argument('--speed', type=float, default=1.0)
    a = ap.parse_args()
    rb, rc = map(float, a.release.split(','))
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                            'stream=width,height,r_frame_rate', '-of', 'json', a.src]))['streams'][0]
    W, H = j['width'], j['height']; n, d = map(int, j['r_frame_rate'].split('/')); fps = n / d
    det = cv2.FaceDetectorYN.create(YUNET, '', (W // 2, H // 2), 0.6)
    rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', a.src, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    # ghi BT.709 có gắn thẻ: để trống thẻ thì trình duyệt (HyperFrames) đọc khác lớp person.webm (bt709) -> lệch màu
    vf = (f'setpts=PTS/{a.speed},' if a.speed != 1 else '') + 'scale=out_color_matrix=bt709:out_range=tv'
    af = f'atempo={a.speed}' if a.speed != 1 else 'anull'
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                           '-i', a.src, '-map', '0:v', '-map', '1:a?', '-vf', vf, '-af', af, '-r', str(round(fps)),
                           '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                           '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', a.out], stdin=subprocess.PIPE)
    size = W * H * 3; i = 0; c = None
    while True:
        b = rd.stdout.read(size)
        if len(b) < size: break
        t = i / fps; i += 1
        f = grade(np.frombuffer(b, np.uint8).reshape(H, W, 3), a.sat)
        if a.flash <= t < rc:   # khoá mặt, zoom nhẹ
            z = 1 + (a.zoom - 1) * (1 - (1 - clamp((t - a.flash) / 0.6)) ** 3) * (1 - eio((t - rb) / max(1e-3, rc - rb)))
            _, fc = det.detect(cv2.resize(f, (W // 2, H // 2)))
            if fc is not None:
                x, y, w, h = fc[0][:4]; p = ((x + w / 2) * 2, (y + h * 0.55) * 2)
                c = p if c is None else (c[0] * 0.8 + p[0] * 0.2, c[1] * 0.8 + p[1] * 0.2)
            cx, cy = c or (W / 2, H * 0.4)
            cw, ch = W / z, H / z
            x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
            f = cv2.warpAffine(f, np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        k = t - a.flash
        if -1 / fps <= k <= 0.3:  # flash: 1 khung trước sáng lên, rồi trắng loá tắt dần
            al = 0.85 if k < 0 else (1 - k / 0.3) ** 2
            f = (f.astype(np.float32) * (1 - al) + 255 * al).astype(np.uint8)
        wr.stdin.write(f.tobytes())
    wr.stdin.close(); wr.wait()
    print('xong:', a.out)


if __name__ == '__main__':
    main()
