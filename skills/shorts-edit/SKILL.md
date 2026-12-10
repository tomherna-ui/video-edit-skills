---
name: shorts-edit
description: Cut vertical Shorts/Reels/TikToks (1080x1920, up to 3:00) from a Twitch VOD, an OBS vertical recording, a league broadcast or a long-form master, with word-by-word captions, bleeped swears, a hook card, tags, stamps, slow-mo replays and an end tag. Covers finding moments, cutting, building, the two-model swear check, previews and posting. Use when the user asks for Shorts, reels or clips from a stream, race or video, or asks to re-cut one.
---

# Vertical Shorts edit

Built from ~80 sim-racing Shorts (Oct–Dec 2026) and every round of feedback on them. Scripts are in `scripts/`, the
caption overlay template in `template/` (rendered with HyperFrames: `npx hyperframes`, node 22+).

## First use

- Fill in `channel.json`: `end_lines` (the two-line end tag, e.g. `["LIVE FRIDAY NIGHTS", "TWITCH.TV/NAME"]`) and
  `name_fixes` (names Whisper misspells, e.g. `{"Rhys": "Reece"}`). Ask the user.
- Check tools: ffmpeg, yt-dlp, node 22+ (set `NODE_BIN` if it isn't `/opt/homebrew/opt/node@22/bin`), Python with
  `mlx-whisper numpy scipy pillow`. Run the Python scripts with that Python (with the README's `uv tool install` it is
  `~/.local/share/uv/tools/mlx-whisper/bin/python`). Run `install.sh` in the repo root if gsap is missing from `template/public/vendor/`.
- Output goes to `$SHORTS_OUT` (default `~/Movies/Shorts/<folder>/`). Keep one **batch folder** per stream with a
  `clips/` subfolder; run batch scripts from there.

## Scripts

- `tx.py <model> <files…>`: Whisper transcript with word times (`mlx-community/whisper-large-v3-turbo`, and
  `whisper-large-v3-mlx` for a second opinion).
- `cut.py`: `setup(url, vod_json, aud)`, then `cut(name, a, b)` fetches just that section of the VOD with
  `yt-dlp --download-sections` and writes `clips/<name>.mp4` + its transcript slice. Also `hold()` (ending freeze),
  `slow()` (muted slow-mo replay), `rewind()`, `mute()`, `camlead=` (late webcam). `CROP`/`BIGCAM` are one stream's
  layout: measure the user's facecam and game boxes on a frame and pass `crop=`.
- `ms.py`: `short(name, folder, pieces=[(clip, a, b)], hook=(line1, line2), tags, stamps, bleeps, skip, repl, fix,
  extra_css, extra_js, layout, divider_y, end_dur)`. Merges pieces (`merge.py`), aligns captions to the voice
  (`align.py`), writes the cfg and builds with `make_short.py`. Tag/stamp/bleep times are `(piece_index, local_t, …)`.
- `make_short.py`: bleeped audio, 1080x1920 base, caption overlay, composite, loudnorm → `comp.mp4`.
- `verify.py comp.mp4`: two-model swear check. `preview.sh comp.mp4 <folder> <name>`: verify + 540p preview.
- `env.py audio.wav a b`: energy envelope for placing bleeps and finding word ends. `lag.py`: measure caption lag.
  `sheet.py`/`sheet2.py`: labelled contact sheets.
- A build takes about 1–2 minutes.

## 1. Find moments

- Transcribe the whole VOD once (`vod.json`) and search it: swears, "oh no", laughs, counts, penalties, names, "replay".
- The keepers tell a **mini story: setup → consequence → funny reaction**, often across a few minutes (stitch pieces).
  Team banter, running gags, stamps/timers that prove a point and the streamer laughing do best. Short reactions with no
  punchline get rejected.
- For sim racing, the sim's lap data (incidents, off-tracks per driver) finds who crashed and when.
- **Give the user a shortlist with quoted lines before building**, unless they named the moments. Ask what must never
  be used (private talk, other people's business).

## 2. Layout

- **std (horizontal stream VOD):** facecam crop on top, a gold divider, the game view below. Face-heavy clips look soft
  from a small webcam crop; use a bigger cam crop (`BIGCAM`).
- **Late webcam:** a USB/GoPro webcam can reach OBS ~0.3 s after the mic, so the mouth lags the voice. Measure on a
  face-crop frame strip against the audio onset, then `cut(..., camlead=0.3)`.
- **native:** an already-vertical recording (OBS vertical canvas, Twitch's vertical VOD): `layout="native",
  divider_y=<cam height>`.
- **Someone else's broadcast clip:** keep the streamer's facecam on top with their own audio from a no-talk moment,
  crop the 16:9 broadcast underneath, tag the driver and `BROADCAST: <producer>`. Broadcast audio is usually music; don't use it.

## 3. Structure

- **Cold open by default** when there's a payoff: the yell/laugh/result first (~5 s), a `rewind()` piece, an
  "X MINUTES EARLIER" tag, then the story. Laughs make good cold opens; dry or sarcastic lines don't.
- **No dead air in the first 2 s.**
- When the clip talks about something that happened to someone else, offer to cut the actual footage into the middle of
  the line, then come back for the punchline.
- A compilation shouldn't jump to a different race or weather at the end.
- **Endings: ≥3 s after the last word, every time** (the most repeated note). Play through the next natural line, then
  `hold(name, c, a, b, pad=3.2)` freezes a closed-mouth frame while the end tag is up; `end_dur=3.4`. `end_dur` alone
  adds no freeze.
- **Never cut on Whisper's end time:** it chops the last syllable. Find the real end (`env.py` or re-transcribe a short
  slice) and cut after it.
- Keep posts ≤ 2:59.

## 4. Captions, text, bleeps

- Word-by-word Saira Condensed, gold active word, red masked swear, black stroke, **no drop shadow** (already the
  default here).
- Captions are aligned to voice onsets automatically. If one still lags, check with `lag.py`.
- `repl` (word replacements) is **global** across the Short: only map unique tokens, never a common word.
- When Whisper mishears a key line, overwrite that clip's `clips/<c>.json` with the large-v3 words (or only words both
  models agree on). Never caption a mumble the models disagree on: cut before it.
- Hook card shows 0–3.2 s. Start tags and stamps at ≥3.4 s (a long tag wraps and hides the hook). Stamps near the end:
  class `stampTop` so they don't cover the end tag.
- To hide one caption over an insert: `extra_js=["tl.set('#capN .line',{opacity:0},T);"]` (find capN in
  `<out>/public/index.html`). Never set visibility on all `.cap`.
- On-screen text stays plain and factual (result, event, car number + name, team, handles). Nothing invented; ask
  before adding hype lines.
- **Bleep every swear and slur; don't cut them out** (unless the user prefers). Measure each on the envelope and pad
  generously (start ~0.2 s earlier than Whisper says). Then `verify.py` on the finished `comp.mp4` with both models and
  repeat until both print `HITS: []`. If a model keeps hearing one from context, cut the line instead.

## 5. Audio

- Final: loudnorm I=-14 → **48 kHz**, AAC 256k (built in). Anything at 96 kHz squeezed into AAC sounds robotic. Previews
  are 48 kHz 160k; ffprobe them.
- Quiet build-up sections (~30 dB down) need their own loudnorm (`cut(..., norm=...)`) so they don't play as silence
  after a loud cold open.
- Licensed music only; credit the artist where the licence asks.

## 6. Previews

- `preview.sh` after each build. **Send every preview into the chat** so the user can watch on their phone; over 30 MB,
  send a 720p copy (`scale=720:-2`, crf 24–25).
- Self-check before sending: the first 2 s, the last 3 s, crops (tile frames), verify output.

## 7. Posting

- Post the **full-res `comp.mp4`**, never the 540p preview or a squeezed <10 MB copy (a viral reel went out pixelated
  at 1 Mbps). Browser automation file uploads cap around 10 MB, so reveal the file in Finder (`open -R`) and the user
  drags it into YouTube Studio, Instagram and TikTok. A cover JPG (<10 MB) can go in by upload.
- YouTube Studio: never press Escape in the upload dialog (leaves a private draft); focus fields by JS
  (`#title-textarea #textbox`, `ytcp-video-description #textbox`, `input[aria-label="Tags"]`) and check
  `document.activeElement` before typing; @mentions only link if you click the suggestion (if the dropdown won't open,
  add them on the video's edit page after publishing); wait for "No issues found" before Publish/Schedule.
- About one a day works better than a flood; schedule the rest.
