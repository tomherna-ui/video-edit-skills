# Video edit skills for Claude Code

Two Claude Code skills for editing YouTube videos on a Mac with Final Cut Pro:

- **shorts-edit**: vertical Shorts/Reels/TikToks from stream VODs or recordings, with word-by-word captions,
  bleeped swears, hook card, tags, stamps, replays and an end tag.
- **review-edit**: long-form talking-head reviews into a Final Cut Pro project (FCPXML), with sync, filler removal,
  punch-in jump cuts, B-roll, voice processing, music, LUTs, animated overlays, end card and thumbnail.

They're the workflow used on Tom's Apex since October 2026, with the lessons from every round of feedback built in.

## Install

1. Install the tools (Homebrew):
   ```bash
   brew install ffmpeg yt-dlp node@22 uv
   ```
2. Python packages for transcription and audio (Apple Silicon):
   ```bash
   uv tool install mlx-whisper --with numpy --with scipy --with pillow
   ```
   The scripts need a Python that has these packages. Claude can find it (`uv tool dir`) or set one up if it's missing.
3. Clone this repo and run the installer. It links both skills into `~/.claude/skills/` and downloads GSAP:
   ```bash
   git clone https://github.com/tomherna-ui/video-edit-skills.git ~/video-edit-skills
   ~/video-edit-skills/install.sh
   ```
4. Start a new Claude Code session and ask, for example, "make some Shorts from last night's stream" or
   "edit my review, the footage is on the card". On first use Claude asks for your channel name, links and stream
   night and saves them in `skills/shorts-edit/channel.json`.

## Updating

```bash
cd ~/video-edit-skills && git pull
```

The skills are linked, not copied, so a pull updates them straight away.

## What's in here

- `skills/shorts-edit/`: `SKILL.md`, the build scripts and the caption template (Saira fonts, see `FONTS.md`).
- `skills/review-edit/`: `SKILL.md`, `reference/` scripts from a real edit (Claude adapts them per video) and
  `graphics/` templates (animated overlays, end card, price card).

Graphics, end cards and fonts are set up for a black and gold brand; ask Claude to restyle them for yours.
