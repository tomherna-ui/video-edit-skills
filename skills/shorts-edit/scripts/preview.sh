#!/bin/bash
# After a build: two-model swear check + 540p preview (48 kHz audio) + a 720p phone copy if the preview is big.
#   preview.sh <path/to/comp.mp4> <preview-folder> <name>
set -e
COMP="$1"; PV="$2"; N="$3"; HERE="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$PV"
PY="${PYTHON:-$HOME/.local/share/uv/tools/mlx-whisper/bin/python}"; [ -x "$PY" ] || PY=python3
"$PY" "$HERE/verify.py" "$COMP" 2>&1 | grep HITS
ffmpeg -v error -y -i "$COMP" -vf scale=540:-2 -c:v libx264 -crf 30 -preset fast -c:a aac -ar 48000 -b:a 160k -movflags +faststart "$PV/preview-$N.mp4"
ffprobe -v error -select_streams a:0 -show_entries stream=sample_rate -of csv=p=0 "$PV/preview-$N.mp4" | grep -q 48000 || echo "WARNING: preview audio is not 48 kHz"
echo "$PV/preview-$N.mp4"
