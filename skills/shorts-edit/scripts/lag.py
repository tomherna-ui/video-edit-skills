import sys,json,subprocess,numpy as np
mp4,js=sys.argv[1],sys.argv[2]
raw=subprocess.run(["ffmpeg","-v","error","-i",mp4,"-ac","1","-ar","16000","-af","highpass=f=120,lowpass=f=4000","-f","s16le","-"],capture_output=True).stdout
x=np.frombuffer(raw,np.int16).astype(float); hop=160  # 10 ms
e=np.array([np.sqrt((x[i:i+400]**2).mean()) for i in range(0,len(x)-400,hop)])
e=np.log(e+1); on=np.clip(np.diff(e,prepend=e[0]),0,None)  # onset strength
d=json.load(open(js)); W=[w for s in d["segments"] for w in s["words"]]
def score(off):
    return sum(on[int((w["start"]+off)*100)-2:int((w["start"]+off)*100)+3].max() for w in W if 0<int((w["start"]+off)*100)-2 and int((w["start"]+off)*100)+3<len(on))
offs=np.arange(-0.6,0.61,0.02); sc=[score(o) for o in offs]
best=offs[int(np.argmax(sc))]
print(f"{mp4.split('/')[-2]}: words={len(W)} best shift={best:+.2f}s (negative = captions are late)")
# per-word: strongest onset within [-0.45,+0.15] of whisper start
dev=[]
for w in W:
    c=int(w["start"]*100); a,b=max(c-45,0),min(c+15,len(on))
    if b<=a: continue
    dev.append((np.argmax(on[a:b])+a-c)/100)
dev=np.array(dev)
print("  per-word onset - whisper start: median %+.2f, |dev|>0.2s: %d%%, >0.3s: %d%%"%(np.median(dev),100*np.mean(np.abs(dev)>0.2),100*np.mean(np.abs(dev)>0.3)))
