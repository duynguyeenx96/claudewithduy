#!/usr/bin/env bash
# Kiểm tra và cài những gì tool cần (macOS, Linux). Gọi: bash setup-env.sh python ffmpeg [node]
# Chỉ dùng trình cài chính thức: Apple Command Line Tools, Homebrew, apt/dnf của hệ điều hành.
# Hỏi trước khi cài. SETUP_DRY=1: chỉ in lệnh sẽ chạy, không cài gì (để thử).
need=("$@")
run() { if [ -n "$SETUP_DRY" ]; then echo "[thử] $*"; else "$@"; fi; }
ask() { [ -n "$SETUP_YES" ] && return 0; read -r -p "$1 [Enter = đồng ý, n = thôi] " a; [ "$a" != "n" ] && [ "$a" != "N" ]; }
brew_env() {
  [ -n "$SETUP_NOBREW" ] && return 1  # chỉ để thử nhánh máy chưa có Homebrew
  for b in /opt/homebrew/bin/brew /usr/local/bin/brew /home/linuxbrew/.linuxbrew/bin/brew; do
    [ -x "$b" ] && eval "$("$b" shellenv)" && return 0
  done
  return 1
}
has() {
  case "$1" in
    python) python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1 ;;
    node) command -v node >/dev/null 2>&1 && command -v npm >/dev/null 2>&1 ;;
    *) command -v "$1" >/dev/null 2>&1 ;;
  esac
}

brew_env
missing=(); for n in "${need[@]}"; do has "$n" || missing+=("$n"); done
[ ${#missing[@]} -eq 0 ] && { echo "Đủ công cụ: ${need[*]}"; exit 0; }
echo "Máy còn thiếu: ${missing[*]}"

if [ "$(uname)" = "Darwin" ]; then
  # Python: Mac chưa có thì cài Command Line Tools của Apple (có sẵn python3), không cần Homebrew.
  if [[ " ${missing[*]} " == *" python "* ]] && ! command -v brew >/dev/null 2>&1; then
    echo "Cài Python bằng Command Line Tools của Apple: một cửa sổ sẽ hiện ra, bấm Cài đặt."
    run xcode-select --install
    echo "Cài xong (vài phút) thì bấm đúp mở lại tool."; exit 1
  fi
  if ! command -v brew >/dev/null 2>&1; then
    echo "Cần Homebrew (trình cài phần mềm phổ biến cho Mac, brew.sh) để cài: ${missing[*]}."
    ask "Cài Homebrew bằng trình cài chính thức? Máy sẽ hỏi mật khẩu đăng nhập Mac." || { echo "Tự cài ở brew.sh rồi mở lại tool."; exit 1; }
    HB=https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh
    if [ -n "$SETUP_DRY" ]; then echo "[thử] /bin/bash -c \"\$(curl -fsSL $HB)\""
    else /bin/bash -c "$(curl -fsSL "$HB")" || { echo "Cài Homebrew lỗi. Thử lại hoặc xem brew.sh."; exit 1; }; fi
    brew_env || [ -n "$SETUP_DRY" ] || { echo "Không thấy Homebrew sau khi cài. Mở lại tool."; exit 1; }
  fi
  pk=(); for n in "${missing[@]}"; do pk+=("$n"); done
  ask "Cài ${pk[*]} bằng Homebrew?" || exit 1
  run brew install "${pk[@]}" || { echo "brew install lỗi."; exit 1; }
elif command -v apt-get >/dev/null 2>&1; then
  pk=(); for n in "${missing[@]}"; do case "$n" in python) pk+=(python3);; node) pk+=(nodejs npm);; *) pk+=("$n");; esac; done
  ask "Cài ${pk[*]} bằng apt (cần mật khẩu sudo)?" || exit 1
  run sudo apt-get update && run sudo apt-get install -y "${pk[@]}" || { echo "apt lỗi."; exit 1; }
elif command -v dnf >/dev/null 2>&1; then
  pk=(); for n in "${missing[@]}"; do case "$n" in python) pk+=(python3);; node) pk+=(nodejs npm);; *) pk+=("$n");; esac; done
  ask "Cài ${pk[*]} bằng dnf (cần mật khẩu sudo)?" || exit 1
  run sudo dnf install -y "${pk[@]}" || { echo "dnf lỗi."; exit 1; }
else
  echo "Tự cài: ${missing[*]} bằng trình quản lý gói của máy, rồi chạy lại."; exit 1
fi

[ -n "$SETUP_DRY" ] && exit 0
for n in "${need[@]}"; do has "$n" || { echo "Vẫn thiếu $n sau khi cài. Mở lại Terminal rồi chạy lại tool."; exit 1; }; done
echo "Đủ công cụ: ${need[*]}"
