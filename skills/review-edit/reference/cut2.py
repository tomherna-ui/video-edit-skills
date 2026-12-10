# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
# v2: remove fillers/stutters, compress long pauses, punch-in/out on every jump cut
import json,numpy as np,wave,re
C=json.load(open('cut.json')); R=16000; H=0.02
FC=json.load(open('fill_check.json'))
KEEP_REAL={"08:48.00-48.26","08:52.40-53.16","06:217.52-217.86"}           # genuine reaction in the breakdown
REM=[]                                                   # (dji, s, t)
for key,txt in FC.items():
    if key in KEEP_REAL: continue
    if re.match(r"^\W*(um+|uh+|eh+|hmm+)\b",txt.lower()) or txt.lower().startswith("but, but"):
        k,r=key.split(":"); s,t=map(float,r.split("-")); REM.append((k,s,t))
REM+= [("06",239.14,239.34),("09",55.12,55.60)]   # it it / so so
# exact cuts (no boundary search): false starts and fillers checked on the envelope
EXACT=[("06",222.10,224.50),("07",24.45,25.72),("07",27.05,28.05),("07",34.25,34.92),("07",38.90,39.45),("09",24.48,25.15),("09",57.20,58.60)]
DRAMA={"Cold open","It broke","Ending"}
ZOOM=1.15
FACE={"C0092":(0.38,0.30),"C0094":(0.47,0.30),"C0106":(0.47,0.30),"C0095":(0.47,0.62)}
cache={}
def env(k):
    if k not in cache:
        w=wave.open(f"wav/{C['DJI'][k]}.16k.wav"); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)
        n=int(len(x)/(H*R)); e=20*np.log10(np.sqrt((x[:n*int(H*R)].reshape(n,-1)**2).mean(1))+1e-9); cache[k]=e-np.percentile(e,10)
    return cache[k]
def speech_bounds(k,s,t):
    e=env(k); i=int(s/H)-1
    while i>0 and e[i]<12: i-=1
    j=int(t/H)+1
    while j<len(e)-1 and e[j]<12: j+=1
    return (i+1)*H,j*H            # end of speech before s, start of speech after t
out=[]; src=[]
for pi,(sec,c,k,a,b,br) in enumerate(C["P"]):
    cuts=[]
    for kk,s,t in REM:
        if kk==k and a<s<b:
            pe,ns=speech_bounds(k,s,t); cuts.append((min(s,pe+0.12),max(t,ns-0.10)))
    cuts+=[(s,t) for kk,s,t in EXACT if kk==k and a<s<b]
    if sec!="Cold open":   # talking: pauses > 0.75 s -> ~0.36 s; drama: pauses > 2 s -> ~0.9 s
        lim,pad=(2.0,0.45) if sec in DRAMA else (0.75,0.18)
        e=env(k); j=int(a/H); run=None
        while j<int(b/H):
            if e[j]<10:
                run=j if run is None else run
            else:
                if run is not None and (j-run)*H>lim: cuts.append((run*H+pad,j*H-pad))
                run=None
            j+=1
    cuts=sorted(cuts); keep=[]; cur=a
    for s,t in cuts:
        if s>cur: keep.append((cur,s))
        cur=max(cur,t)
    keep.append((cur,b))
    keep=[(x,y) for x,y in keep if y-x>=0.3]
    for x,y in keep:
        out.append([sec,c,k,round(x,3),round(y,3),[]]); src.append(pi)
# zoom: toggle on every cut where the A camera continues; reset to wide when the camera changes
z=0; prev=None
for p in out:
    p.append(0 if p[1]!=prev else 1-z); z=p[6]; prev=p[1]
# b-roll laid on the final timeline in whole shots (frames), spanning the jump cuts under it
F=lambda v: round(v*25)
tl=[]; T=0
for p in out: tl.append(T); T+=F(p[4])-F(p[3])
def map_t(pi,m):
    for j,p in enumerate(out):
        if src[j]==pi and m<=p[4]: return tl[j]+max(0,F(m)-F(p[3]))
BR=[]
for pi,(sec,c,k,a,b,br) in enumerate(C["P"]):
    for bc,bi,b0,b1 in br:
        t0,t1=map_t(pi,b0),map_t(pi,b1)
        if t1-t0>=25: BR.append([bc,F(bi),t0,t1])
# record scratch: freeze on the last frame of the conclusion, punch in harder, scratch + a beat, then the breakdown
SCRATCH_N=40   # frames (1.16 s): 0.95 s scratch + a beat of silence
j=max(i for i,p in enumerate(out) if p[0]=="Conclusion")
e=out[j][4]; ins=tl[j]+F(out[j][4])-F(out[j][3]); out.insert(j+1,["Scratch",out[j][1],"SFX",e,round(e+SCRATCH_N/25,3),[],2])
for b in BR:
    if b[2]>=ins: b[2]+=SCRATCH_N; b[3]+=SCRATCH_N
json.dump({**C,"SCRATCH":None,"FREEZE_ZOOM":1.35,"BR":BR,"SLOMO":0.5,"P":out,"ZOOM":ZOOM,"FACE":FACE},open('cut2.json','w'),indent=0)
t=sum(p[4]-p[3] for p in out)
print("pieces",len(out),"removed",len(REM),"fillers; duration",f"{int(t//60)}:{t%60:04.1f}")
