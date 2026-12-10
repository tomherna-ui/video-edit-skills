# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
import mlx_whisper, json, glob, os, sys, time
S=sys.argv[1]; pat=sys.argv[2]
P="Tom's Apex sim racing review. Asetek SimSports La Prima button box, suede rim, Invicta wheelbase, Pagnian, iRacing, RaceHub, paddles, rotary encoders, quick release, edit note."
for f in sorted(glob.glob(f"{S}/wav/{pat}.16k.wav")):
    out=f"{S}/tx/{os.path.basename(f).replace('.16k.wav','')}.json"
    if os.path.exists(out): continue
    r=mlx_whisper.transcribe(f,path_or_hf_repo="mlx-community/whisper-large-v3-turbo",word_timestamps=True,language="en",initial_prompt=P,condition_on_previous_text=False)
    json.dump(r,open(out,"w")); print(os.path.basename(out), len(r["segments"]), flush=True)
print("ALLDONE",pat)
