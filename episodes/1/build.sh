#!/bin/bash
# Tập 1 "Rớt lầu", 40 s: bash episodes/1/build.sh [OUT.mp4]. On a Mac with Chrome, after install.sh --films.
# Mận and the bedroom are Blender (acts1.py, room.py); Não, Chân and the office are drawn in toon.js and film.js.
# Works in workspace/clip2d/films/tap-1. voice/ and bed/ are kept there: delete one to have it made again.
# The starts of the lines in timing.py were set by ear and eye to one set of takes: after new voices, read its OVERLAP lines.
set -euo pipefail
E=$(cd "$(dirname "$0")"; pwd); cd "$E/../.."; T="$PWD/workspace/clip2d/tools"; D="$PWD/workspace/clip2d/films/tap-1"
OUT=${1:-$PWD/.outputs/clip2d/cong-ty-man/tap-1-rot-lau.mp4}; export PATH="$T/bin:$T/node/bin:$PATH"
mkdir -p "$D/voice" "$(dirname "$OUT")"; cp -R "$E"/. "$D"
PY="$T/venv/bin/python"; V="$T/voices"
if [ ! -f "$D/voice/spoken.json" ]; then "$PY" "$D/voices.py"; HF_HOME="$V/hf" HF_HUB_OFFLINE=1 "$V/venv/bin/python" scripts/speak.py "$D/request.json" "$D/voice"; fi
PYTHONPATH=scripts "$PY" "$D/timing.py"
[ -f "$D/bed/s1/074.png" ] || bash "$D/beds.sh"
node "$D/render.cjs" "$D/picture.mp4"
"$PY" "$D/audio.py"
ffmpeg -v error -y -i "$D/picture.mp4" -i "$D/sound.wav" -c:v copy -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "$OUT"
