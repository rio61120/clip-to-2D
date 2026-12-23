#!/usr/bin/env bash
# Install the clip-to-2d runtime (venv, HyperFrames, MediaPipe models) into $CLIP2D_WORKSPACE/tools.
# Checks everything the machine must already have before downloading anything. Safe to run again.
set -eu
cd "$(dirname "$0")"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"

os="$(uname -s)"
case "$os" in
  Darwin)
    if [ "$(uname -m)" != arm64 ]; then
      echo 'clip-to-2d needs a Mac with Apple Silicon: MediaPipe has no build for Intel Macs.' >&2; exit 40
    fi ;;
  Linux) ;;
  *) echo 'clip-to-2d does not run on Windows itself. Use WSL (Ubuntu) and run install.sh there.' >&2; exit 40 ;;
esac

missing=''
brew_items=''
need() { missing="$missing  - $1
"; brew_items="$brew_items $2"; }

python=''
for py in "${PYTHON:-python3}" python3.14 python3.13 python3.12 python3.11; do
  if "$py" -c 'import sys, venv, ensurepip; sys.exit(not (3, 11) <= sys.version_info < (3, 15))' 2>/dev/null; then
    python="$py"; break
  fi
done
[ -n "$python" ] || need 'Python 3.11 to 3.14 with venv' 'python@3.13'

node -e 'const [a, b] = process.versions.node.split(".").map(Number); process.exit(a > 22 || (a === 22 && b >= 19) ? 0 : 1)' 2>/dev/null \
  && command -v npm >/dev/null 2>&1 || need 'Node.js 22.19 or newer, with npm' node

if ! command -v ffprobe >/dev/null 2>&1 || ! command -v ffmpeg >/dev/null 2>&1; then
  need 'FFmpeg (ffmpeg and ffprobe)' ffmpeg
else
  case "$(ffmpeg -hide_banner -encoders 2>/dev/null)" in *libx264*) ;; *) need 'an FFmpeg with libx264 (this one has none)' ffmpeg ;; esac
fi

chrome=''
for item in "${HYPERFRAMES_BROWSER_PATH:-}" '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' google-chrome chromium; do
  if [ -n "$item" ] && { [ -f "$item" ] || command -v "$item" >/dev/null 2>&1; }; then chrome="$item"; break; fi
done
[ -n "$chrome" ] || need 'Google Chrome' '--cask google-chrome'

if [ -n "$missing" ]; then
  {
    echo 'Install these first, then run install.sh again (nothing was downloaded):'
    printf '%s' "$missing"
    if [ "$os" = Darwin ]; then
      echo 'With Homebrew (https://brew.sh):'
      formulas="${brew_items/ --cask google-chrome/}"
      [ -z "$formulas" ] || echo "  brew install$formulas"
      [ -n "$chrome" ] || echo '  brew install --cask google-chrome'
    else
      echo 'On Ubuntu or Debian: sudo apt install python3 python3-venv ffmpeg chromium'
      echo 'Node.js: https://nodejs.org/en/download (the apt version is often too old)'
    fi
  } >&2
  exit 40
fi

"$python" scripts/setup.py "$@"
echo
scripts/clip-to-2d doctor --net && rc=0 || rc=$?
if [ "$rc" -eq 0 ]; then
  echo 'Ready. Ask your agent: "Biến clip này thành hoạt hình: <link>"'
fi
exit "$rc"
