#!/usr/bin/env bash
# Install the clip-to-2d runtime on macOS or Linux (on Windows it hands over to install.ps1). Safe to run again.
# Nothing has to be there already, and nothing of the machine is changed: all of it goes into $CLIP2D_WORKSPACE/tools.
# bash install.sh: clips into animation. bash install.sh --films: films from a script too (Vietnamese voices and Blender).
set -eu
cd "$(dirname "$0")"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"

os="$(uname -s)"
case "$os" in
  Darwin) if [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" != 1 ]; then
      echo 'clip-to-2d needs a Mac with Apple Silicon (M1 or newer): MediaPipe has no build for Intel Macs.' >&2; exit 40
    fi
    platform=darwin-arm64 ;;
  Linux) case "$(uname -m)" in x86_64) platform=linux-x64 ;; aarch64|arm64) platform=linux-arm64 ;; *) platform="linux-$(uname -m)" ;; esac ;;
  MINGW*|MSYS*|CYGWIN*) exec powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(cygpath -w "$PWD/install.ps1")" "$@" ;;
  *) echo "clip-to-2d runs on macOS, Linux and Windows, not on $os." >&2; exit 40 ;;
esac

python=''
for py in "${PYTHON:-python3}" python3.14 python3.13 python3.12 python3.11; do
  # Apple's /usr/bin/python3 is too old, and without the developer tools it opens a dialog
  if [ "$os" = Darwin ] && [ "$(command -v "$py" 2>/dev/null)" = /usr/bin/python3 ]; then continue; fi
  if "$py" -c 'import platform, sys, venv, ensurepip; sys.exit(not ((3, 11, 4) <= sys.version_info < (3, 15) and platform.machine() in ("arm64", "aarch64", "x86_64")))' 2>/dev/null; then
    python="$py"; break
  fi
done

if [ -z "$python" ]; then   # bring our own; the same place scripts/clip2d/workspace.py works out
  base="$PWD"
  case "$base" in */.agents/skills/*|*/.claude/skills/*) base="$(cd ../../.. && pwd)" ;; esac
  tools="${CLIP2D_WORKSPACE:-$base/workspace/clip2d}/tools"
  python="$tools/python/bin/python3"
  if ! "$python" -c '' 2>/dev/null; then
    read -r _ version _ sha url <<EOF
$(grep "^python [^ ]* $platform " toolchain.lock)
EOF
    [ -n "${url:-}" ] || { echo "clip-to-2d cannot run on this computer ($platform)." >&2; exit 40; }
    echo "0/5 Python $version (30 MB)..."
    mkdir -p "$tools"
    pack="$tools/python.tar.gz"
    if command -v curl >/dev/null 2>&1; then curl -fsSL --retry 5 -o "$pack" "$url"
    elif command -v wget >/dev/null 2>&1; then wget -q -O "$pack" "$url"
    else echo 'Install curl first (sudo apt install curl), then run install.sh again.' >&2; exit 40; fi
    got="$( (sha256sum "$pack" 2>/dev/null || shasum -a 256 "$pack") | cut -d' ' -f1)"
    [ "$got" = "$sha" ] || { rm -f "$pack"; echo 'Python: sha256 mismatch after download; refusing to install it.' >&2; exit 30; }
    rm -rf "$tools/python"
    tar -xzf "$pack" -C "$tools"
    rm -f "$pack"
  fi
fi

"$python" scripts/setup.py "$@"
echo
scripts/clip-to-2d doctor --net && rc=0 || rc=$?
if [ "$rc" -eq 0 ] || [ "$rc" -eq 10 ]; then
  echo 'Ready. Ask your agent: "Biến clip này thành hoạt hình: <link>"'
  rc=0
fi
exit "$rc"
