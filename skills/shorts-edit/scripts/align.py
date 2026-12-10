# Snap Whisper word starts to real voice onsets (Whisper runs ~0.15 s late, 1 in 4 words >0.3 s off).
import json, subprocess, numpy as np
def align(mp4, js, back=0.35, fwd=0.05, lead=0.12):
    raw=subprocess.run(["ffmpeg","-v","error","-i",mp4,"-ac","1","-ar","16000","-af","highpass=f=150,lowpass=f=3800","-f","s16le","-"],capture_output=True,check=True).stdout
    x=np.frombuffer(raw,np.int16).astype(float); hop=160
    n=(len(x)-400)//hop; e=np.array([np.sqrt((x[i*hop:i*hop+400]**2).mean()) for i in range(n)])
    e=np.log(e+1); on=np.clip(np.diff(e,prepend=e[0]),0,None); thr=np.percentile(on,90)
    d=json.load(open(js)); prev=0.0; moved=0
    for s in d["segments"]:
        for w in s["words"]:
            c=int(w["start"]*100); a,b=max(c-int(back*100),0),min(c+int(fwd*100),len(on))
            t=w["start"]-lead
            if b>a:
                k=int(np.argmax(on[a:b]))+a
                if on[k]>=thr: t=k/100
            t=max(t,prev+0.06, 0.0); 
            if abs(t-w["start"])>0.01: moved+=1
            w["start"]=round(t,3); w["end"]=max(w["end"],t+0.08); prev=t
        if s["words"]: s["start"]=s["words"][0]["start"]
    json.dump(d,open(js,"w")); return moved
