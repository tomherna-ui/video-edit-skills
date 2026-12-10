# Two-model swear check on a finished Short: python verify.py comp.mp4  (repeat until both print HITS: [])
import sys, re, mlx_whisper, subprocess, tempfile, os
SW=re.compile(r"(fuck|shit|bitch|cunt|retard|fag|nigg|cock|wank|dick|bastard|piss)",re.I)
f=sys.argv[1]; wav=os.path.join(tempfile.mkdtemp(),"v.wav")
subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-ac","1","-ar","16000",wav],check=True)
for m in ["mlx-community/whisper-large-v3-turbo","mlx-community/whisper-large-v3-mlx"]:
    r=mlx_whisper.transcribe(wav,path_or_hf_repo=m,word_timestamps=True,language="en",condition_on_previous_text=False)
    hits=[(round(w["start"],2),w["word"]) for s in r["segments"] for w in s.get("words",[]) if SW.search(w["word"])]
    print(m.split("/")[1],"HITS:",hits)
