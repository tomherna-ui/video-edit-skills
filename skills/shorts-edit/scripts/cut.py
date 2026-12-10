# Cut Short pieces straight from a Twitch VOD (or any yt-dlp URL) into ./clips/<name>.mp4 + <name>.json.
# Usage in a batch script (run from the batch folder):
#   import sys; sys.path.insert(0, "<skill>/scripts"); import cut as C
#   C.setup(url="https://www.twitch.tv/videos/123", vod_json="vod.json", aud="vod.mp4")   # aud optional
#   C.cut("crash", 3605.2, 3631.0)            # VOD seconds
#   C.hold("crash_e", "crash", 20.1, 25.8)    # clip-local seconds, freezes the last frame for 3.2 s (the ending)
# CROP is one stream layout (facecam box top-right, in-car view centre). Measure yours on a frame and pass crop=.
import json, subprocess, os
URL=None; SEC=os.path.abspath("sec"); T={"segments":[]}; AUD=None; _lag={}
CROP="[0:v]crop=528:298:1360:763,scale=1080:610:flags=lanczos[cam];[0:v]crop=860:1044:480:0,scale=1080:1310:flags=lanczos[g];[cam][g]vstack,fps=60[v]"
BIGCAM="[0:v]crop=400:298:1400:763,scale=1080:805:flags=lanczos[cam];[0:v]crop=860:888:480:60,scale=1080:1115:flags=lanczos[g];[cam][g]vstack,fps=60[v]"
ENC=["-c:v","libx264","-preset","fast","-crf","14","-r","60","-c:a","aac","-ar","48000","-b:a","256k"]
def setup(url, vod_json=None, aud=None, sec_dir="sec"):
    """url: the VOD. vod_json: full-VOD Whisper transcript (word timestamps). aud: optional full-VOD audio/video file,
    used to measure where each downloaded section really starts (yt-dlp sections start on a keyframe)."""
    global URL,T,AUD,SEC
    URL=url; AUD=aud; SEC=os.path.abspath(sec_dir); os.makedirs(SEC,exist_ok=True); os.makedirs("clips",exist_ok=True)
    if vod_json: T=json.load(open(vod_json))
def hms(s): s=float(s); return f"{int(s//3600)}:{int(s%3600//60):02d}:{s%60:06.3f}"
def fetch(a,b):
    A=max(0,int(a)-2); B=int(b)+3; p=f"{SEC}/s_{A}_{B}.mp4"
    if not os.path.exists(p):
        subprocess.run(["yt-dlp","--no-update","-q","-f","1080p60/best","--download-sections",f"*{hms(A)}-{hms(B)}","--force-keyframes-at-cuts","-o",p,URL],check=True)
    return p, a-(A+lag(p,A))
def pcm(src,ss,t):
    import numpy as np
    raw=subprocess.run(["ffmpeg","-v","error","-ss",str(ss),"-t",str(t),"-i",src,"-ac","1","-ar","8000","-f","s16le","-"],capture_output=True,check=True).stdout
    return np.frombuffer(raw,np.int16).astype(np.float32)
def lag(p,A):
    # true VOD time of the section's t=0 is A+lag: cross-correlate its audio with the full-VOD audio
    if not AUD: return 0.0
    import numpy as np
    if p in _lag: return _lag[p]
    x=pcm(p,0,6); y=pcm(AUD,max(0,A-4),14); x=x-x.mean(); y=y-y.mean()
    n=len(x)+len(y); F=np.fft.rfft; c=np.fft.irfft(F(y,n)*np.conj(F(x,n)),n)[:len(y)]
    L=round(int(np.argmax(c))/8000-(A-max(0,A-4)),3); _lag[p]=L
    print("lag",os.path.basename(p),L); return L
def cut(name,a,b,norm="loudnorm=I=-16:TP=-1.5:LRA=11",crop=None,camlead=0.0):
    """a,b in VOD seconds. camlead: a webcam (e.g. GoPro) that reaches OBS late shows the mouth behind the voice;
    camlead=0.3 takes only the cam box from 0.3 s later. Game view and audio are untouched."""
    src,off=fetch(a,b); fc=crop or CROP; inp=["-ss",str(round(off,3)),"-t",str(round(b-a,3)),"-i",src]
    if camlead:
        # the cam crop must be the first crop in the filter
        fc=fc.replace("[0:v]crop=","[1:v]crop=",1); inp+=["-ss",str(round(off+camlead,3)),"-t",str(round(b-a,3)),"-i",src]
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*inp,"-filter_complex",fc,"-map","[v]","-map","0:a",
        "-af",norm+",aresample=48000",*ENC,f"clips/{name}.mp4"],check=True)
    segs=[]
    for s in T["segments"]:
        ws=[dict(w,start=round(w["start"]-a,3),end=round(w["end"]-a,3)) for w in s.get("words",[]) if a<=w["start"]<b]
        if ws: segs.append(dict(start=ws[0]["start"],end=ws[-1]["end"],text="",words=ws))
    json.dump(dict(segments=segs),open(f"clips/{name}.json","w"))
    print(name," ".join(f"{w['word'].strip()}@{w['start']:.1f}" for s in segs for w in s["words"]))
def mute(name,c,a,b):
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",str(a),"-t",str(round(b-a,3)),"-i",f"clips/{c}.mp4","-af","volume=0",*ENC,f"clips/{name}.mp4"],check=True)
    json.dump(dict(segments=[]),open(f"clips/{name}.json","w"))
def hold(name,c,a,b,pad=3.2):
    """The ending: clip c[a:b] then freeze the last frame in silence for pad seconds (pick a closed-mouth frame)."""
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",str(a),"-t",str(round(b-a,3)),"-i",f"clips/{c}.mp4","-vf",f"tpad=stop_mode=clone:stop_duration={pad}","-af",f"apad=pad_dur={pad}",*ENC,f"clips/{name}.mp4"],check=True)
    d=json.load(open(f"clips/{c}.json")); ws=[dict(w,start=round(w["start"]-a,3),end=round(w["end"]-a,3)) for s in d["segments"] for w in s["words"] if a<=w["start"]<b]
    json.dump(dict(segments=[dict(start=ws[0]["start"],end=ws[-1]["end"],text="",words=ws)] if ws else []),open(f"clips/{name}.json","w"))
def slow(name,c,a,b,f=0.5):
    """Muted slow-motion REPLAY piece (crashes, brake checks)."""
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",str(a),"-t",str(round(b-a,3)),"-i",f"clips/{c}.mp4","-vf",f"setpts=PTS/{f},fps=60","-af",f"atempo={f},volume=0",*ENC,f"clips/{name}.mp4"],check=True)
    json.dump(dict(segments=[]),open(f"clips/{name}.json","w"))
def rewind(name,c,a,dur=1.5):
    """Quick reverse 'rewind' for cold opens: c[a:a+2*dur] reversed at 2x, desaturated, quiet."""
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",str(a),"-t",str(dur*2),"-i",f"clips/{c}.mp4","-vf","reverse,setpts=PTS/2,hue=s=0.2","-af","areverse,atempo=2,volume=0.35",*ENC,f"clips/{name}.mp4"],check=True)
    json.dump(dict(segments=[]),open(f"clips/{name}.json","w"))
