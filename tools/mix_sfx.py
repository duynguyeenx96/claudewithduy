#!/usr/bin/env python3
"""Trộn SFX vào video (giữ hình, giữ tiếng gốc), dựng lệnh ffmpeg bằng Python (không qua zsh: "[$i:a]" bị zsh
hiểu :a là đường dẫn, làm giọng bị nhân đôi).

  python3 tools/mix_sfx.py in.mp4 out.mp4 cues.json [--speed 1.1]
cues.json: [["whoosh-03", 2.8, 0.3], ["pop-01", 5.1, 0.3], ...]   # tên file trong sfx/ của fx-pack-1, giây, âm lượng
  tên bắt đầu bằng "/" là đường dẫn file: [file, giây, âm lượng, cắt_từ, cắt_đến, tốc_độ] (mặc định cắt 0-0.2s).
--speed: tăng tốc cả hình + tiếng (giữ cao độ); mốc cues vẫn ghi theo video vào, tự chia.
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SFX = os.path.join(ROOT, 'plugins/fx-pack-1/skills/effects/sfx')


def main():
    src, out, cues = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
    sp = float(sys.argv[sys.argv.index('--speed') + 1]) if '--speed' in sys.argv else 1.0
    inp, fc, lab = ['-i', src], '', ''
    for k, cue in enumerate(cues):
        name, t, vol = cue[:3]; ext = name.startswith('/')
        ta, tb = (cue[3], cue[4]) if len(cue) > 4 else (0, 0.2)
        tempo = float(cue[5]) if len(cue) > 5 else 1.0
        inp += ['-i', name if ext else os.path.join(SFX, name + '.m4a')]
        trim = f'atrim={ta}:{tb},asetpts=PTS-STARTPTS,atempo={tempo},afade=t=out:st={(tb - ta) / tempo - 0.15:.2f}:d=0.15' if ext else 'atrim=0:1.2,afade=t=out:st=0.9:d=0.3'
        fc += f'[{k + 1}:a]{trim},volume={vol},adelay={int(float(t) / sp * 1000)}:all=1[s{k}];'
        lab += f'[s{k}]'
    if sp != 1:
        fc += f'[0:v]setpts=PTS/{sp}[vv];[0:a]atempo={sp}[a0];[a0]{lab}amix=inputs={len(cues) + 1}:duration=first:normalize=0[a]'
        venc = ['-map', '[vv]', '-r', '30', '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p']
    else:
        fc += f'[0:a]{lab}amix=inputs={len(cues) + 1}:duration=first:normalize=0[a]'
        venc = ['-map', '0:v', '-c:v', 'copy']
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', fc, *venc, '-map', '[a]',
                           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', out])
    print('xong:', out)


if __name__ == '__main__':
    main()
