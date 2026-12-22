#!/usr/bin/env bash
# Install the clip-to-2d runtime (venv, HyperFrames, MediaPipe models) into $CLIP2D_WORKSPACE/tools.
set -eu
cd "$(dirname "$0")"
for py in "${PYTHON:-python3}" python3.13 python3.12 python3.11; do
  if "$py" -c 'import sys; sys.exit(sys.version_info < (3,11))' 2>/dev/null; then
    exec "$py" scripts/setup.py "$@"
  fi
done
echo 'clip-to-2d needs Python 3.11+ with venv.' >&2
exit 40
