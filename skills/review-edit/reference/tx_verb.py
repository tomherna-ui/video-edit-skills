# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
import mlx_whisper, json, sys
S=sys.argv[1]
P="Umm, so, uh, I- I bought this, um, button box. Uh, it's, like, you know, the the wheel. Hmm. Ah, yeah."
for k in ["06","07","08","09"]:
    n={"06":"DJI_06_20261012_205822","07":"DJI_07_20261012_212000","08":"DJI_08_20261012_220427","09":"DJI_09_20261012_221716"}[k]
    r=mlx_whisper.transcribe(f"{S}/wav/{n}.16k.wav",path_or_hf_repo="mlx-community/whisper-large-v3-turbo",word_timestamps=True,language="en",initial_prompt=P,condition_on_previous_text=False)
    json.dump(r,open(f"{S}/tx/{n}.verb.json","w")); print(k,flush=True)
