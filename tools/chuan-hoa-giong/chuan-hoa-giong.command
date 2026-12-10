#!/bin/bash
# Bấm đúp để chạy. Lần đầu: chuột phải, chọn Mở để qua cảnh báo bảo mật của macOS.
# Thiếu Python/FFmpeg thì setup-env.sh hỏi rồi cài giúp.
cd "$(dirname "$0")"
PORT="${PORT:-8769}"
bash setup-env.sh python ffmpeg || { read -r -p "Enter để đóng"; exit 1; }
for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)" && break; done
(sleep 1; open "http://localhost:$PORT") &
PORT="$PORT" exec python3 server.py
