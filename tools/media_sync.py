#!/usr/bin/env python3
"""Đồng bộ video site lên bucket media (tải từ domain media riêng, không nằm trong repo).

  python3 tools/media_sync.py            # tải lên file mới/đã đổi, cập nhật site/src/data/media.json
  python3 tools/media_sync.py --check    # chỉ in file nào sẽ tải, không tải

Nguồn: site/media/** (gitignore, chỉ nằm trên máy). Đặt video vào đúng đường dẫn site dùng,
vd site/media/videos/modules/fx-pack-2.mp4 -> trong modules.json ghi "videos/modules/fx-pack-2.mp4".
media.json (có trong git) giữ mã băm từng file; hàm u() trong site/src/lib.ts gắn ?v=<mã> nên
dựng lại video cùng tên thì trình duyệt và cache lấy bản mới ngay.
"""
import hashlib, json, mimetypes, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'site/media'
MANIFEST = ROOT / 'site/src/data/media.json'
BUCKET = 'claudewithduy-media'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()[:10]


def main():
    check = '--check' in sys.argv
    old = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    new, todo = {}, []
    for p in sorted(SRC.rglob('*')):
        if not p.is_file() or p.name.startswith('.'): continue
        key = p.relative_to(SRC).as_posix(); new[key] = sha(p)
        if old.get(key) != new[key]: todo.append((key, p))
    gone = sorted(set(old) - set(new))
    for key, p in todo:
        print(('sẽ tải ' if check else 'tải ') + key)
        if check: continue
        ct = mimetypes.guess_type(p.name)[0] or 'application/octet-stream'
        subprocess.run(['npx', '--prefix', str(ROOT / 'site'), 'wrangler', 'r2', 'object', 'put', f'{BUCKET}/{key}', '--file', str(p),
                        '--remote', '--content-type', ct, '--cache-control', 'public, max-age=31536000, immutable'],
                       check=True, capture_output=True)
    for key in gone: print('không còn trên máy (giữ trên bucket, bỏ khỏi media.json):', key)
    if not check:
        MANIFEST.write_text(json.dumps(new, indent=1, ensure_ascii=False) + '\n')
    print(f'{len(todo)} file {"cần tải" if check else "đã tải"}, {len(new)} file trong media.json')


if __name__ == '__main__':
    main()
