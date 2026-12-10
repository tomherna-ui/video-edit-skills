# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
# Static clip gain per piece: sections brought to one speech level, lines inside a section nudged at most +-3 dB (x0.6). No riding.
import json,numpy as np,subprocess,os,itertools
S=os.path.dirname(os.path.abspath(__file__)); C=json.load(open(f"{S}/cut2.json")); AR=16000
A="<PROJECT>/Audio/DJI Mic/2026-10-12 La Prima review/cleaned/"
cache={}
def pcm(k):
    if k not in cache: cache[k]=np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",A+C["DJI"][k]+" EQ.wav","-ac","1","-ar",str(AR),"-f","f32le","-"]),np.float32).astype(float)
    return cache[k]
def level(k,a,b):
    x=pcm(k)[int(a*AR):int(b*AR)]; H=int(0.05*AR); n=len(x)//H
    if n<4: return None
    r=20*np.log10(np.sqrt((x[:n*H].reshape(n,H)**2).mean(1))+1e-9); act=r[r>r.max()-18]
    return float(np.percentile(act,70)) if len(act)>3 else None
lv=[level(p[2],p[3],p[4]) if p[2]!="SFX" else None for p in C["P"]]
TARGET=-20.0; gains=[0.0]*len(lv)
for sec,idx in itertools.groupby(range(len(lv)),key=lambda i:C["P"][i][0]):
    idx=[i for i in idx if lv[i] is not None]
    if not idx: continue
    med=float(np.median([lv[i] for i in idx]))
    for i in idx:
        g=(TARGET-med)+float(np.clip(med-lv[i],-3,3))*0.6
        p=C["P"][i]; x=pcm(p[2])[int(p[3]*AR):int(p[4]*AR)]; pk=20*np.log10(np.abs(x).max()+1e-9)
        gains[i]=round(min(g,-1.5-pk),2)          # never push a clip's peak above -1.5 dBFS
json.dump(gains,open(f"{S}/clipgain.json","w"))
for sec,idx in itertools.groupby(range(len(lv)),key=lambda i:C["P"][i][0]):
    idx=list(idx); g=[gains[i] for i in idx]; print(f"{sec:18s} gain {min(g):+.1f} .. {max(g):+.1f} dB")
