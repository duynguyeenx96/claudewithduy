#!/bin/bash
# Bấm đúp để chạy. Lần đầu: chuột phải, chọn Mở để qua cảnh báo bảo mật của macOS.
# Thiếu Python/Node.js thì setup-env.sh hỏi rồi cài giúp.
cd "$(dirname "$0")"
PORT="${PORT:-8768}"
bash setup-env.sh python node || { read -r -p "Enter để đóng"; exit 1; }
for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)" && break; done
[ -d node_modules/@pilio ] || npm install --ignore-scripts || { echo "npm install lỗi"; read -r -p "Enter để đóng"; exit 1; }
(sleep 1; open "http://localhost:$PORT") &
PORT="$PORT" exec python3 server.py
