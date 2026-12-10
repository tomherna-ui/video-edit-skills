# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
import numpy as np, glob, os, json, sys
from scipy.signal import fftconvolve
S=sys.argv[1]; R=8000
def load(p): return np.fromfile(p,dtype=np.int16).astype(np.float32)
memos={os.path.basename(p)[:6]:load(p) for p in sorted(glob.glob(f"{S}/wav/DJI_*.raw"))}
def norm(x): x=x-x.mean(); return x/(np.linalg.norm(x)+1e-9)
def best_for(c):
    cn=norm(c); L=len(cn); best=(0,None,None)
    for n,m in memos.items():
        if len(m)<L: continue
        corr=fftconvolve(m,cn[::-1],mode='valid')
        cs=np.concatenate([[0],np.cumsum(m.astype(np.float64)**2)]); e=np.sqrt(np.maximum(cs[L:]-cs[:-L],0))+1e-9
        cc=corr/e; i=int(np.argmax(cc))
        if cc[i]>best[0]: best=(float(cc[i]),n,i/R)
    return best
res={}
for p in sorted(glob.glob(f"{S}/wav/2026*.raw")):
    name=os.path.basename(p)[:-4].split('_')[1]; c=load(p); D=len(c)/R
    wins=[(0,min(D,20))] if D<60 else [(s,s+20) for s in np.arange(5,D-20,max(30,(D-25)/6))]
    out=[]
    for a,b in wins:
        seg=c[int(a*R):int(b*R)]
        if len(seg)<R: continue
        sc,n,t=best_for(seg); out.append((round(sc,3),n,round(t-a,3) if t is not None else None,round(a,1)))
    res[name]={"dur":round(D,2),"wins":out}; print(name,round(D,1),out,flush=True)
json.dump(res,open(f"{S}/sync.json","w"),indent=1)
