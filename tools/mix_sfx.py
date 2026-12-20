#!/usr/bin/env python3
"""Trộn SFX vào video (giữ hình, giữ tiếng gốc), dựng lệnh ffmpeg bằng Python (không qua zsh: "[$i:a]" bị zsh
hiểu :a là đường dẫn, làm giọng bị nhân đôi).

  python3 tools/mix_sfx.py in.mp4 out.mp4 cues.json [--speed 1.1] [--warm nhe|day|sang|sangro] [--voice voice.mov]
cues.json: [["whoosh-03", 2.8, 0.3], ["pop-01", 5.1, 0.3], ...]   # tên file trong sfx/ của fx-pack-1, giây, âm lượng
  tên bắt đầu bằng "/" là đường dẫn file: [file, giây, âm lượng, cắt_từ, cắt_đến, tốc_độ] (mặc định cắt 0-0.2s).
--speed: tăng tốc cả hình + tiếng (giữ cao độ); mốc cues vẫn ghi theo video vào, tự chia.
--warm: chỉnh chất giọng (nhe/day = ấm, sang/sangro = sáng cho giọng trầm) rồi chuẩn hoá về -15 LUFS (cùng bộ lọc với tools/chuan-hoa-giong; "day" = bản C đã chốt 2026-12-09).
--voice: lấy giọng từ file khác (vd aroll.mov PCM chưa qua AAC) thay cho tiếng của in.mp4 (in.mp4 có thể câm, vd bản render HyperFrames).
Mức đã chốt (đo 2026-12-09): giọng -15 LUFS; flash-camera 0.18; whoosh 0.22-0.3, pop 0.25-0.35, slice 0.3, click 0.4.
Cuối chuỗi luôn chặn trần -1.5 dB (alimiter 0.84): để 0.95 thì file AAC lên tới -0.1 dBTP.
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'chuan-hoa-giong'))
from server import WARM  # noqa: E402  (cùng bộ lọc làm ấm với tool kéo-thả)
LIMIT = 'alimiter=limit=0.84:level=false'

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SFX = os.path.join(ROOT, 'plugins/fx-pack-1/skills/effects/sfx')


def main():
    src, out, cues = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    sp = float(arg('--speed', 1.0))
    warm = arg('--warm', '')
    if warm not in WARM:
        sys.exit('--warm chỉ nhận nhe hoặc day')
    inp, fc, lab = ['-i', src], '', ''
    vin = 0
    if arg('--voice'):
        inp += ['-i', arg('--voice')]; vin = 1
    voice = (WARM[warm] + 'loudnorm=I=-15:TP=-1.5:LRA=8') if warm else 'anull'
    for k, cue in enumerate(cues):
        name, t, vol = cue[:3]; ext = name.startswith('/')
        ta, tb = (cue[3], cue[4]) if len(cue) > 4 else (0, 0.2)
        tempo = float(cue[5]) if len(cue) > 5 else 1.0
        inp += ['-i', name if ext else os.path.join(SFX, name + '.m4a')]
        k_in = len(inp) // 2 - 1
        trim = f'atrim={ta}:{tb},asetpts=PTS-STARTPTS,atempo={tempo},afade=t=out:st={(tb - ta) / tempo - 0.15:.2f}:d=0.15' if ext else 'atrim=0:1.2,afade=t=out:st=0.9:d=0.3'
        fc += f'[{k_in}:a]{trim},volume={vol},adelay={int(float(t) / sp * 1000)}:all=1[s{k}];'
        lab += f'[s{k}]'
    if sp != 1:
        fc += f'[0:v]setpts=PTS/{sp}[vv];[{vin}:a]atempo={sp},{voice}[a0];[a0]{lab}amix=inputs={len(cues) + 1}:duration=first:normalize=0,{LIMIT}[a]'
        venc = ['-map', '[vv]', '-r', '30', '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p']
    else:
        fc += f'[{vin}:a]{voice}[a0];[a0]{lab}amix=inputs={len(cues) + 1}:duration=first:normalize=0,{LIMIT}[a]'
        venc = ['-map', '0:v', '-c:v', 'copy']
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', fc, *venc, '-map', '[a]',
                           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', out])
    print('xong:', out)


if __name__ == '__main__':
    main()
