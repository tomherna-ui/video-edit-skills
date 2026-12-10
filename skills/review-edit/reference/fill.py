# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
import json,numpy as np,wave
C=json.load(open('cut.json')); R=16000; H=0.02
def load(n):
    w=wave.open(f"wav/{n}.16k.wav"); return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)
cache={}
def feats(k):
    if k in cache: return cache[k]
    x=load(C['DJI'][k]); n=int(len(x)/(H*R)); fr=x[:n*int(H*R)].reshape(n,-1)
    e=20*np.log10(np.sqrt((fr**2).mean(1))+1e-9); fl=np.percentile(e,10)
    zc=(np.abs(np.diff(np.sign(fr),axis=1))>0).mean(1)  # zero-crossing rate: low for voiced 'umm'
    cache[k]=(e-fl,zc); return cache[k]
def words(k):
    out=[]
    for f in (f"tx/{C['DJI'][k]}.json",f"tx/{C['DJI'][k]}.verb.json"):
        r=json.load(open(f)); out+=[(w['start'],w['end'],w['word'].strip()) for s in r['segments'] for w in s['words']]
    return out
res={}
for i,(sec,c,k,a,b,br) in enumerate(C["P"]):
    e,zc=feats(k); W=words(k)
    real=[(s,t,wd) for s,t,wd in W if a<=s<b and wd.lower().strip(',.') not in ('um','umm','uh','ah','hmm','uhm')]
    # covered = union of word spans, but whisper stretches spans; shrink long words to 0.6s
    cov=np.zeros(len(e),bool)
    for s,t,wd in real:
        t=min(t,s+0.6); cov[int(s/H):int(t/H)+1]=True
    runs=[];cur=None
    for j in range(int(a/H),int(b/H)):
        on=e[j]>14 and not cov[j]
        if on and cur is None: cur=j
        if not on and cur is not None:
            if (j-cur)*H>=0.18: runs.append((cur*H,j*H,float(np.mean(zc[cur:j]))))
            cur=None
    res[i]=runs
    if runs: print(i,sec,k," ".join(f"{s:.2f}-{t:.2f}(zc{z:.2f})" for s,t,z in runs))
json.dump(res,open('fill_cand.json','w'))
