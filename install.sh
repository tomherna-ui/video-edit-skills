#!/bin/bash
# Installs the two skills into Claude Code by linking them into ~/.claude/skills,
# so a later `git pull` in this folder updates them. Safe to run again.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p ~/.claude/skills
for s in shorts-edit review-edit; do
  if [ -e ~/.claude/skills/$s ] && [ ! -L ~/.claude/skills/$s ]; then
    echo "~/.claude/skills/$s already exists and isn't a link; leaving it alone"; continue
  fi
  ln -sfn "$HERE/skills/$s" ~/.claude/skills/$s && echo "linked $s"
done
# GSAP (animation library used by the caption overlay); not stored in the repo
G="$HERE/skills/shorts-edit/template/public/vendor/gsap.min.js"
[ -f "$G" ] || curl -fsSL https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js -o "$G" && echo "gsap ready"
for t in ffmpeg ffprobe yt-dlp node; do command -v $t >/dev/null || echo "missing: $t  (brew install ${t/ffprobe/ffmpeg})"; done
PY=~/.local/share/uv/tools/mlx-whisper/bin/python; [ -x "$PY" ] || PY=python3
"$PY" -c "import mlx_whisper, numpy, scipy, PIL" 2>/dev/null && echo "python ok: $PY" || echo "missing Python packages: see README (mlx-whisper, numpy, scipy, pillow)"
echo "Done. Start a new Claude Code session and ask it to edit a Short or a review."
