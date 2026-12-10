# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
# Music bed for the La Prima review: sequence + crossfades, ducked 15 dB under the voice, record-stop on the freeze
import json,numpy as np,subprocess,wave,sys
from scipy.ndimage import uniform_filter1d,maximum_filter1d
S=sys.argv[1]; C=json.load(open(f"{S}/cut2.json")); AR=48000; FPS=25; END=8.0
M="<PROJECT>/Audio/Music/AudioJungle - Lounge Chill Background Pack/selectedsounds_"
def load(p): return np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",p,"-ac","2","-ar",str(AR),"-f","f32le","-"]),np.float32).astype(float).reshape(-1,2)
F=lambda v: round(v*FPS); T=0; mark={}
for p in C["P"]:
    if p[0] not in mark: mark[p[0]]=T/FPS
    T+=F(p[4])-F(p[3])
TOT=T/FPS; L=int((TOT+END)*AR)
t_intro,t_fz,t_end=mark["Intro"],mark["Scratch"],mark["Ending"]
bed=np.zeros((L,2))
def place(x,at,fin=0.0,fout=0.0):
    a=int(at*AR); x=x[:max(0,L-a)].copy(); n=len(x)
    if fin: k=min(n,int(fin*AR)); x[:k]*=np.linspace(0,1,k)[:,None]
    if fout: k=min(n,int(fout*AR)); x[n-k:]*=np.linspace(1,0,k)[:,None]
    bed[a:a+n]+=x
# review bed: three tracks, 3 s crossfades, cut at the freeze
seq=[load(M+"lounge-chill-background_main-01_full.wav"),load(M+"stylish-podcast_main-01_full.wav"),load(M+"sunny-hiphop_main-01_full.wav")]
at=t_intro; XF=3.0
for i,x in enumerate(seq):
    room=t_fz-at
    if room<=0: break
    x=x[:int(min(len(x)/AR,room+1.0)*AR)]
    place(x,at,fin=(1.5 if i==0 else XF),fout=XF); at+=len(x)/AR-XF
# record stop: speed falls 1 -> 0 over 0.8 s starting at the freeze, then silence until the ending
a=int(t_fz*AR); stop=0.8; tt=np.arange(int(stop*AR))/AR; pos=(tt-tt**2/(2*stop))*AR
src=bed[a:a+int(stop*AR)+10].copy()
rs=np.stack([np.interp(pos,np.arange(len(src)),src[:,c]) for c in (0,1)],1)*np.linspace(1,0.2,len(tt))[:,None]
bed[a:]=0; bed[a:a+len(rs)]=rs
# ending + end card: the 60 s version, ending with the end card
short=load(M+"lounge-chill-background_short-01_60sec.wav")
st=max(t_end,TOT+END-len(short)/AR); off=st-(TOT+END-len(short)/AR)
place(short[int(off*AR):],st,fin=3.0,fout=1.5)
# ducking: music sits 15 dB under the voice while he talks, 9 dB under in pauses and on the end card
w=wave.open(f"{S}/pv4/dji.wav"); v=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)/32768
v=np.concatenate([v,np.zeros(L-len(v))])[:L]
H=int(0.05*AR); n=L//H; vr=20*np.log10(np.sqrt((v[:n*H].reshape(n,H)**2).mean(1))+1e-9)
act=vr>np.percentile(vr,20)+15; act=maximum_filter1d(act.astype(float),9)>0          # hold ~0.45 s past each word
speech=np.median(vr[act]) if act.any() else -20
mr=20*np.log10(np.sqrt((bed[:n*H].reshape(n,H,2)**2).mean((1,2)))+1e-9); mus=np.median(mr[mr>-60])
g_talk=speech-15-mus; g_gap=speech-9-mus
g=np.where(act,g_talk,g_gap)
g[int(t_fz*AR/H):int((t_fz+1.0)*AR/H)]=speech-6-mus     # record stop: audible
g[int((TOT-0.5)*AR/H):]=speech-1-mus                 # end card: music is the only sound
g=uniform_filter1d(g,6)
gs=np.interp(np.arange(L),np.arange(n)*H+H/2,g); bed*=(10**(gs/20))[:,None]
out=f"{S}/music_bed.wav"; w=wave.open(out,"wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(AR)
w.writeframes((np.clip(bed,-1,1)*32767).astype(np.int16).tobytes()); w.close()
print(f"intro {t_intro:.1f} freeze {t_fz:.1f} ending {t_end:.1f} total {TOT:.1f}+{END}  talk gain {g_talk:.1f} dB")
