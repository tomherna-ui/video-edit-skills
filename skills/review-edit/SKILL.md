---
name: review-edit
description: Edit a long-form talking-head video (gear review, explainer) shot on a camera plus a separate mic recording, with silent B-roll, into a Final Cut Pro FCPXML rough cut plus a frame-exact low-res preview. Covers audio sync, transcription, take selection, filler/stutter removal, pause tightening, punch-in/out jump cuts, B-roll, voice processing, music bed, grade LUTs, animated overlays, end card, thumbnail and YouTube upload. Use when the user has shot a review or long-form video and the footage is ready, or asks to re-cut one.
---

# Long-form review edit (Final Cut Pro)

A preset built over ~16 versions of a real gear review (Oct 2026) and the notes from every round of feedback since.
Working scripts from that edit are in `reference/`; overlay, end card and price card templates are in `graphics/`.
**Copy a reference script into the project's work folder and adapt its paths and lists; don't rewrite from scratch.**
The paths in them are placeholders (`<PROJECT>`, `<MEDIA>`, `<SCRATCH>`), and clip names, cut lists and prices are
that project's.

Before the first edit for a new person, ask and note: camera and frame rate, mic (and whether it records internally),
where footage lives, their channel name, links, stream schedule, brand colours, and whether they want captions.

## Requirements

Mac with Final Cut Pro, ffmpeg/ffprobe, Python 3 with `mlx-whisper numpy scipy pillow`, node 22+, Google Chrome
(headless renders). Check free disk space first (`df -h ~`).

## Pipeline and scripts

| Step | Reference |
|---|---|
| Sync camera to mic by audio cross-correlation | `sync3.py` |
| Transcribe (normal + verbatim filler pass) | `tx2.py`, `tx_verb.py` |
| Find filler/stutter candidates | `fill.py` |
| Cut list: fillers, pauses, zooms, B-roll, freeze | `cut2.py` |
| Static clip gain per piece | `clipgain.py` |
| Music bed: sequence, ducking, record stop | `music.py` |
| FCPXML builder (lanes, zooms, LUTs, overlays) | `build_fcp3.py` + `lutref.py` |
| Frame-exact preview | `preview4.py` |
| Optional .srt subtitles / preview caption track | `captions2.py`, `cap_track.py` |
| LED-flicker band removal | `destripe2.py` |
| Grade → .cube LUTs | `grade2.py` (helpers) + `grade3.py` (the approved gentle grade) |
| Read LUT names back from an FCP export | `v3find.py` |
| Thumbnail subject cut-out (Apple Vision) | `mask.swift` |
| Contact sheets | `sheet.py` |
| Animated overlays (4K ProRes 4444 with alpha) | `graphics/ov.html`, `jobs.json`, `render.mjs` |

## Sources

- **Camera:** reference footage where it is (card or local folder) rather than copying 4K you don't need. The camera
  audio is only a scratch track for sync.
- **Mic internal recording** (e.g. DJI Mic WAVs, 48 kHz 24-bit) is the real audio. Copy the WAVs used into the project.
- **Don't trust the clocks.** Camera and mic clocks were 28.5 min apart on the first shoot. Sync by cross-correlating
  audio (sync3.py at 8 kHz). A score above ~0.18 is reliable; check several windows on long clips for drift.
  The relationship is `memo = off + clip`.
- **Silent clips** (no mic match, Whisper output is gibberish) are B-roll. Label them from contact sheets.
- **Flag gaps** (mic audio with no video, or video with no mic audio) to the user; don't silently drop them.
- **Diffusion-filter B-roll** (e.g. a CineBloom filter): glowing, blown highlights are the intended look. Don't grade
  them down or call them a fault; still flag focus, shake and clipped audio.

## Takes

- Transcribe with mlx_whisper large-v3-turbo, `language="en"`, word timestamps, `condition_on_previous_text=False`,
  and an `initial_prompt` with product names. Also run a verbatim pass with a prompt full of fillers ("Umm, so, uh,
  I- I…"), because the normal pass drops "um"s.
- Presenters often speak **edit notes** during takes ("edit note: cut everything before this"). Obey them and never
  include them in the cut.
- For repeated intros, use the **last clean take** of each line. Whisper merges a false start into the clean take, so
  check the start of each line on the audio energy envelope.

## Structure (what worked)

1. **Cold open, 10–15 s:** the payoff or twist.
2. **Intro**, with product B-roll over the name.
3. **Price and where it was bought**, early.
4. Why → controls → build → compatibility → quality → extras → in the box → conclusion → anything that happened → ending.
- **Twist structure:** keep the conclusion before a twist as the setup, trimmed to the punchline line, then a hard cut:
  freeze frame on the last A-cam frame punched in to 1.35× (FCPXML timeMap hold: two timepts with the same `value`),
  ~1 s of silence, a "record stop" on the music, then the twist. A synthesised record scratch sounded "weird"; don't.

## Cutting style (apply by default)

- **Punch in/out on every jump cut:** alternate wide and 1.15× within a continuous camera run, reset to wide when the
  camera changes. Anchor the zoom on the face (measure the face position per setup, e.g. (0.38, 0.30)).
  FCPXML: `<adjust-transform position="qx*(1-s) qy*(1-s)" scale="s s"/>` with q in % of frame height from centre,
  y up. Verified in FCP.
- **Remove "um"/"uh" and stutters** ("but, but, but", "it it"). Find voiced runs no word covers, transcribe each run
  padded ±0.15 s and cut the ones that come back as um/uh/eh/hmm. An uncovered run can also be a repeated phrase.
  Keep hesitations that are genuine reactions.
- **Handling noise** (a button falling, a clatter) looks like a word to the detector. Broadband clatter has a
  zero-crossing rate ≥0.2 vs ~0.05–0.09 for voice. End the line before it.
- **Tighten pauses:** talking sections >0.75 s → ~0.36 s; dramatic sections only >2 s → ~0.9 s.
- Pad joins ~0.12 s before and 0.10 s after speech; check every join on the envelope.
- **Never end a piece on Whisper's word-end time**: times lag and long words run past them, so the last syllable gets
  chopped. Find the real end (`silencedetect` on the slice or re-transcribe a short slice) and listen to the tail.
- **B-roll as whole shots** on the final timeline, spanning the jump cuts under it. Never slice B-roll per sub-piece
  (it shows as random 0.3–1 s fragments). Slow-mo B-roll at 50% with optical flow: FCPXML
  `timeMap frameSampling="optical-flow"` mapping the whole asset linearly, clip `start` in retimed time.
- **Endings:** hold ≥3 s after the last word with music playing out into the end card.

## Voice

- **Clean internal mic recordings (noise floor ~-60 dB): NO DeepFilterNet or ML denoise, NO speech leveller/rider.**
  Both were tried: denoise sounded robotic, the rider pumped "up and down".
- Chain: `highpass=f=80,equalizer=f=300:t=q:w=1:g=-3,equalizer=f=3200:t=q:w=1.2:g=3,highshelf=f=8000:g=2,deesser=i=0.25,acompressor=threshold=-24dB:ratio=2.5:attack=10:release=150:makeup=3`.
- **Static clip gain per piece** (clipgain.py): each section's median speech to -20 dB, lines nudged ≤±1.8 dB, peaks
  ≤-1.5 dBFS, written as `<adjust-volume amount="+x dB"/>` on each voice clip. Different setups (desk vs rig) were
  13 dB apart before this.
- Noisy phone-memo audio is the exception where DeepFilterNet3 (`--pf`) + EQ helped. Never use vocoder-style
  "enhancers" (robot voice).
- **Keep final audio at 48 kHz.** `loudnorm` silently upsamples; always add `aresample=48000` after it. Check
  previews with ffprobe.

## Music

- Licensed tracks only; keep the purchase zip as proof.
- music.py: no music in the cold open; review tracks in sequence with 3 s crossfades, ducked 15 dB under the voice
  while talking and 9 dB in pauses; record stop at a freeze (speed 1→0 over 0.8 s); silence through a dramatic beat;
  a 60 s version lined up so its natural outro lands on the end card. Master to -14 LUFS.

## Grade

- **Keep it close to the camera.** Chasing "pro targets" with linear exposure gain blew faces out like a spotlight,
  raised clipping 5× and wall noise ~35%, and each version looked worse. The approved grade (grade3.py): wall-based
  white balance, a small power-curve mid lift (gamma 1.0–1.15), contrast 1.04, saturation +5%, 25% skin pull, endpoints
  fixed so nothing new clips. Bright and open, not dark and moody (unless the user wants that).
- **Always compare against the untouched camera frame** (face mean/p99, clipped %, wall noise). The grade must never
  be noisier or hotter than the source.
- LED flicker bands drift, so a static row profile can add stripes. destripe2.py measures the ripple per frame and
  divides it out. Compare against the original on a flat wall.
- **LUTs in Final Cut:** effect `FxPlug:14B39AEF-607D-42DF-98DD-DB3DD345E925` (Custom LUT). Its `LUT` param (key 3)
  references Final Cut's own hash, created when a LUT is first loaded through **Choose Custom LUT…** (multi-select
  works). To map hashes to names: apply each LUT, File > Export XML, decode with v3find.py; lutref.py rebuilds the param
  from a captured template. `<filter-video>` goes last in each asset-clip, Input/Output params `"0 (Rec. 709)"`.

## Captions

- Ask. The original channel wanted **no on-screen captions on long-form**, only the overlays. captions2.py makes an
  optional `.srt` for YouTube: fix product terms, drop um/uh, ≤38 characters and ≤3.2 s per line, split at pauses
  ≥0.45 s. Snap word starts to voice onsets first (Whisper runs ~0.15 s late; see `shorts-edit/scripts/align.py`).

## Graphics

- **Overlays:** render every overlay **full-frame 3840x2160 ProRes 4444** already in position (FCP ignored
  `adjust-conform type="none"` and blew a small card up over the face). Keep graphics in corners or lower-left, never
  over the face. Italic titles need padding-right or the clip-path reveal cuts the last letter.
  `graphics/render.mjs` drives headless Chrome over raw CDP (no npm); stills: `STILL=0.3,1,2.5 node render.mjs <out> id1,id2`.
- **End card** (`graphics/end.html`): rebrand with the user's badge, name, links and stream night; screenshot at 4K,
  fade-in and a 3.5% push-in, 8 s.
- **Price card**: the `price` job in jobs.json (rows, total, currency, shop).
- Anti-alias everything and zoom-check diagonal edges at 3× for stair-steps.

## FCPXML

- 4K sequence at the camera's frame rate, a marker per section. Camera clips muted (-96 dB), mic WAV connected on
  lane -1, B-roll lane 1 (muted), music lane -2, overlays lanes 3–6.
- Markers go **after** connected clips (DTD order). Validate with `xmllint --dtdvalid` against the FCPXML DTD copied
  out of the Final Cut bundle.
- **Format IDs must not collide with asset IDs** (assets r2, r3…; a format called "r9" clashed). Name extra formats
  with letters. Check every asset's `format=` points at a `<format>`.
- Clips with a timeMap hold start local time at 0, not the source in-point: anything attached needs `offset` from 0.
- **Never point Final Cut or long ffmpeg jobs at big files in iCloud Drive** (they get offloaded and reads hang). Keep a
  local media folder per video (e.g. `~/Movies/<Channel>/<Video> media/`).
- Import: `open -a "Final Cut Pro" file.fcpxml`, the user picks the library. Import errors can hide behind the Media
  Import window: read the alert text via System Events.
- Never type into Final Cut via computer use unless a screenshot shows the expected dialog is open.

## Preview and self-check

- **Never build the preview by concatenating separately encoded A/V pieces** (AAC priming drifted lips by up to 2 s).
  preview4.py: video pieces with exact `-frames:v` counts plus one continuous audio track built with the same frame
  maths as the FCPXML.
- Measure sync by cross-correlating the mic track against the camera scratch track in 10 s windows: every window
  ≤40 ms. Scan for flash frames (`select='gt(scene,0.25)'`, flag shots under 0.6 s).
- Whisper the preview back and read every line for doubled phrases, clipped words and leftover fillers. Tile frames
  every 5 s to check zooms don't crop the head.
- Send the preview into the chat (it reaches the user's phone if it's under 30 MB; make a 720p copy if not).
- If the user asks to fix one small spot, change only that spot and keep the version they liked.

## Export, thumbnail, upload

- The user exports from Final Cut (File → Share → Export File, H.264, 4K, to a local folder, not iCloud). Wait until
  the file size is stable, then ffprobe it.
- **Thumbnail:** the real reaction frame + product cut-out (`mask.swift`) + 2–3 big words, built in HTML at 2560×1440
  and screenshotted. Check for stripes and artefacts.
- **Upload pack:** thumbnail + title, description (price breakdown, specs, pros/cons, chapters from the section times,
  links), tags ≤500 chars. Paid promotion + #ad only for sponsored gear.
- **YouTube Studio via the browser:** the user drags the full-res file in (browser file upload caps around 10 MB, and
  a squeezed copy looks pixelated). Never press Escape in the upload dialog (it leaves a private draft). Focus fields by
  JS (`#title-textarea #textbox`, `ytcp-video-description #textbox`, `input[aria-label="Tags"]`) and check
  `document.activeElement`. @mentions only link when you click the dropdown suggestion; if it won't open, add them on
  the video's edit page after publishing. Wait for "No issues found" before Publish.
- **Teaser Short:** use the shorts-edit skill: cold open on the payoff, a "FULL REVIEW / ON MY CHANNEL" card, ≥3 s
  ending; after publishing set **Related video** on the Short's edit page.
