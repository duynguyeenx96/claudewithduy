#!/usr/bin/env bash
# Linux (và macOS qua terminal): bash start.sh. Thiếu Python/FFmpeg thì setup-env.sh hỏi rồi cài giúp.
cd "$(dirname "$0")"
PORT="${PORT:-8769}"
bash setup-env.sh python ffmpeg || exit 1
for b in /opt/homebrew/bin/brew /usr/local/bin/brew /home/linuxbrew/.linuxbrew/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)" && break; done
(sleep 1; xdg-open "http://localhost:$PORT" 2>/dev/null || open "http://localhost:$PORT" 2>/dev/null) &
PORT="$PORT" exec python3 server.py
