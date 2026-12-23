#!/usr/bin/env python3
"""Nhạc nền có lúc vào lúc ra (không chạy suốt), trộn lên video đã dựng xong. Hình chép nguyên, chỉ mã hoá lại tiếng.

  python3 tools/music_bed.py in.mp4 out.mp4 nhac.mp3 --on 3.0-13.8,38-45.6,85.3-end [--level 0.14] [--ramp 0.8]

--on: các đoạn có nhạc, tính theo giây của in.mp4 ("end" = hết video). Mỗi đoạn lên dần --ramp giây TRƯỚC mốc vào
  (trừ đoạn bắt đầu ở 0) và xuống dần --ramp giây SAU mốc ra; cuối video tắt dần 1.5s.
--level: 0.14 trên một bài khoảng -18 LUFS cho nền khoảng -35 LUFS, dưới giọng (-15 LUFS) chừng 20 dB. Bài to/nhỏ hơn thì
  chỉnh --level theo (hoặc --target-lufs để tự tính từ độ to đo được của bài).
Mức + cách đặt đã chốt (2026-12-09): nhạc chỉ vào SAU tiếng flash của hook, có mặt ở các đoạn demo + lời kêu gọi cuối,
  tắt ở những đoạn nói dài. Cuối chuỗi chặn trần -1.5 dB (alimiter 0.84).
"""
import argparse, re, subprocess


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))


def lufs(p):
    err = subprocess.run(['ffmpeg', '-nostats', '-i', p, '-vn', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'\bI:\s+(-?[0-9.]+) LUFS', err)[-1])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('music')
    ap.add_argument('--on', required=True)
    ap.add_argument('--level', type=float, default=0.14)
    ap.add_argument('--target-lufs', type=float, default=None, help='độ to của nền khi đang bật, vd -35 (thay cho --level)')
    ap.add_argument('--ramp', type=float, default=0.8)
    ap.add_argument('--loop', action='store_true', help='cho phép lặp bài nhạc ngắn hơn video')
    a = ap.parse_args()
    D = dur(a.src); L = dur(a.music)
    if L < D and not a.loop:
        raise SystemExit(f'nhạc chỉ dài {L:.0f}s, video dài {D:.0f}s: nghe sẽ bị lặp. Chọn bài dài hơn, hoặc thêm --loop nếu chủ ý lặp')
    if a.target_lufs is not None:
        a.level = 10 ** ((a.target_lufs - lufs(a.music)) / 20)
    on = []
    for part in a.on.split(','):
        s, e = part.split('-')
        on.append((max(0.0, float(s)), D if e.strip() == 'end' else min(D, float(e))))
    terms = []
    for s, e in on:
        up = f'if(lt(t,{s:.2f}),max(0,1-({s:.2f}-t)/{a.ramp}),1)' if s > 0 else '1'
        down = f'if(gt(t,{e:.2f}),max(0,1-(t-{e:.2f})/{a.ramp}),1)'
        terms.append(f'({up})*({down})')
    expr = f"{a.level:.4f}*min(1,{'+'.join(terms)})"
    fc = (f"[1:a]aloop=loop=-1:size=2e9,atrim=0:{D:.2f},asetpts=PTS-STARTPTS,volume='{expr}':eval=frame,afade=t=out:st={max(0, D - 1.5):.2f}:d=1.5[m];"
          f"[0:a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.84:level=false[a]")
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', a.src, '-i', a.music, '-filter_complex', fc, '-map', '0:v?', '-map', '[a]',
                           '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', a.out])
    print(f"nhạc (mức {a.level:.3f}) vào: " + ', '.join(f'{s:.1f}-{e:.1f}s' for s, e in on) + ' | xong: ' + a.out)


if __name__ == '__main__':
    main()
