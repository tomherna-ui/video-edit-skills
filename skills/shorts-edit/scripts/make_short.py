# Build one vertical Short from a cfg (see SKILL.md). Usually called through ms.short().
import json, os, re, html, subprocess, shutil, sys, wave
import numpy as np
FPS=30
HERE=os.path.dirname(os.path.abspath(__file__))
TEMPLATE=os.path.join(HERE,"..","template")
NODE=os.environ.get("NODE_BIN","/opt/homebrew/opt/node@22/bin")   # HyperFrames needs node 22+
CHANNEL=json.load(open(os.path.join(HERE,"..","channel.json")))
SWEAR=re.compile(r"(fuck|shit|bitch|cunt|retard|fag|cock|wank|dick|bastard|piss)",re.I)
def run(*a,**k): subprocess.run(list(a),check=True,**k)
def build(cfg):
    W=cfg["dir"]; os.makedirs(W+"/public",exist_ok=True)
    for d in ["fonts","vendor"]:
        if not os.path.exists(f"{W}/public/{d}"): shutil.copytree(f"{TEMPLATE}/public/{d}",f"{W}/public/{d}")
    open(f"{W}/style.css","w").write(open(f"{TEMPLATE}/style.css").read().replace(".cap{left:40px;width:1000px;top:900px",".cap{left:40px;width:1000px;top:975px"))
    segs=cfg["segs"]; outs=[];o=0
    for a,b in segs: outs.append(o); o+=b-a
    DUR=round(o,3)
    def m(t):
        for (a,b),oo in zip(segs,outs):
            if a<=t<b: return oo+(t-a)
        return None
    # ---- audio with bleeps ----
    asrc=cfg.get("audio_src",cfg["src"]); aoff=cfg.get("audio_off",0.0)
    run("ffmpeg","-v","error","-y","-i",asrc,"-vn","-ac","2","-ar","48000",f"{W}/a.wav") if aoff==0 else run("ffmpeg","-v","error","-y","-ss",str(aoff),"-t",str(segs[-1][1]+2),"-i",asrc,"-vn","-ac","2","-ar","48000",f"{W}/a.wav")
    w=wave.open(f"{W}/a.wav"); sr=w.getframerate(); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,2).astype(float)
    for a,b in cfg["bleeps"]:
        i,j=int(a*sr),int(b*sr); n=j-i; t=np.arange(n)/sr; env=np.minimum(1,np.minimum(t,n/sr-t)/0.01)
        bp=0.28*32767*np.sin(2*np.pi*1000*t)*env; x[i:j,0]=bp; x[i:j,1]=bp
    ow=wave.open(f"{W}/ab.wav","w"); ow.setnchannels(2); ow.setsampwidth(2); ow.setframerate(sr); ow.writeframes(np.clip(x,-32768,32767).astype(np.int16).tobytes()); ow.close()
    # ---- video base ----
    DL="delogo=x=1282:y=184:w=600:h=32"
    parts=[]
    for k,(a,b) in enumerate(segs):
        p=f"{W}/p{k}.mov"; parts.append(p)
        if cfg["layout"]=="combo":
            vo=cfg["vert_off"]
            fc=f"[0:v]fps=30,{DL},crop=889:1080:{cfg.get('gx',456)}:0,scale=1080:1312:flags=lanczos[g];[1:v]fps=30,crop=1080:608:0:960[cam];[cam][g]vstack[v]"
            run("ffmpeg","-v","error","-y","-ss",str(a),"-to",str(b),"-i",cfg["src"],"-ss",str(a+vo),"-to",str(b+vo),"-i",cfg["vert"],"-ss",str(a),"-to",str(b),"-i",f"{W}/ab.wav",
                "-filter_complex",fc,"-map","[v]","-map","2:a","-c:v","libx264","-preset","medium","-crf","16","-g","30","-pix_fmt","yuv420p","-c:a","pcm_s16le",p)
        elif cfg["layout"]=="native":
            run("ffmpeg","-v","error","-y","-ss",str(a),"-to",str(b),"-i",cfg["src"],"-ss",str(a),"-to",str(b),"-i",f"{W}/ab.wav",
                "-map","0:v","-map","1:a","-vf","fps=30,scale=1080:1920"+(f",split[f][t];[t]crop=1080:{cfg.get('cam_h',610)}:0:0,{cfg['cam_grade']}[c];[f][c]overlay=0:0" if cfg.get("cam_grade") else ""),"-c:v","libx264","-preset","medium","-crf","16","-g","30","-pix_fmt","yuv420p","-c:a","pcm_s16le",p)
        else:   # "std": facecam crop on top + in-car crop below. Crops are for one stream layout: pass cfg["std_filter"] for yours
            fc=cfg.get("std_filter") or f"[0:v]fps=30,{DL},split[a][b];[a]crop=402:233:1358:762,scale=1080:626:flags=lanczos[cam];[b]crop=902:1080:{cfg.get('gx',450)}:0,scale=1080:1294:flags=lanczos[g];[cam][g]vstack[v]"
            run("ffmpeg","-v","error","-y","-ss",str(a),"-to",str(b),"-i",cfg["src"],"-ss",str(a),"-to",str(b),"-i",f"{W}/ab.wav",
                "-filter_complex",fc,"-map","[v]","-map","1:a","-c:v","libx264","-preset","medium","-crf","16","-g","30","-pix_fmt","yuv420p","-c:a","pcm_s16le",p)
    open(f"{W}/list.txt","w").write("".join(f"file '{p}'\n" for p in parts))
    run("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{W}/list.txt","-c:v","copy","-c:a","aac","-b:a","192k",f"{W}/base.mp4")
    divider_y=cfg.get("divider_y",608 if cfg["layout"]=="combo" else 626)
    # ---- captions ----
    q=lambda t: round(round(t*FPS)/FPS,4)
    fix=cfg.get("fix",{}); words=[]
    for s in json.load(open(cfg["tx"]))["segments"]:
        first=True
        for wd in s["words"]:
            t=wd["word"].strip(); a=m(wd["start"])
            if a is None or not t: continue
            if any(x0<=wd["start"]<x1 for x0,x1 in cfg.get("skip",[])): continue
            key=f"{wd['start']:.2f}"
            if key in fix:
                if fix[key] is None: continue
                t=fix[key]
            bl=bool(SWEAR.search(t))
            if bl: t=SWEAR.sub(lambda mm: mm.group(0)[0]+"*"*(len(mm.group(0))-1),t)
            words.append(dict(t=t.upper(),a=a,e=m(wd["end"]) or a+0.3,bleep=bl,brk=first)); first=False
    chunks=[];cur=[]
    for wd in words:
        if cur and (len(cur)>=3 or wd["a"]-cur[-1]["e"]>0.6 or wd["brk"]): chunks.append(cur);cur=[]
        cur.append(wd)
        if re.search(r"[.,?!]$",wd["t"]): chunks.append(cur);cur=[]
    if cur: chunks.append(cur)
    hosts=[];js=[]
    for i,c in enumerate(chunks):
        a=c[0]["a"]; nxt=chunks[i+1][0]["a"] if i+1<len(chunks) else DUR
        e=min(max(min(nxt,c[-1]["e"]+0.7,DUR),a+0.35),nxt)   # never stack two caption lines
        spans="".join(f'<span class="w" id="w{i}_{k}">{html.escape(wd["t"])}</span>' for k,wd in enumerate(c))
        hosts.append(f'<div class="cap clip" id="cap{i}" data-start="{q(a)}" data-duration="{q(e-a)}" data-track-index="4"><div class="line">{spans}</div></div>')
        js.append(f"tl.fromTo('#cap{i} .line',{{scale:0.7,opacity:0}},{{scale:1,opacity:1,duration:0.14,ease:'back.out(2.5)'}},{q(a)});")
        for k,wd in enumerate(c):
            js.append(f"tl.fromTo('#w{i}_{k}',{{color:'#ffffff',scale:1}},{{color:'{'#ff3b3b' if wd['bleep'] else '#f6c84c'}',scale:1.12,duration:0.08}},{q(max(a,wd['a']))});")
            if k<len(c)-1: js.append(f"tl.to('#w{i}_{k}',{{color:'#ffffff',scale:1,duration:0.08}},{q(max(a,c[k+1]['a']))});")
    h1,h2=cfg["hook"]
    hosts.append(f'<div class="hook clip" id="hook" data-start="0" data-duration="3.2" data-track-index="5"><div class="h1">{html.escape(h1)}</div><br/><div class="h2">{html.escape(h2)}</div></div>')
    js+=["tl.fromTo('#hook .h1',{x:-120,opacity:0},{x:0,opacity:1,duration:0.35,ease:'power3.out'},0.05);","tl.fromTo('#hook .h2',{x:120,opacity:0},{x:0,opacity:1,duration:0.35,ease:'power3.out'},0.35);","tl.to('#hook',{opacity:0,duration:0.3},2.9);"]
    for k,ft in enumerate(cfg.get("flash",[])):
        FL=m(ft)
        hosts.append(f'<div class="flash clip" id="flash{k}" data-start="{q(FL)}" data-duration="0.5" data-track-index="6" style="top:{divider_y+3}px"></div>')
        js.append(f"tl.fromTo('#flash{k}',{{opacity:0.85}},{{opacity:0,duration:0.45,ease:'power2.out'}},{q(FL)});")
    for k,(txt,ts,dd) in enumerate(cfg.get("tags",[])):
        T=m(ts)
        hosts.append(f'<div class="replay clip" id="tag{k}" data-start="{q(T)}" data-duration="{dd}" data-track-index="7" style="top:{divider_y+40}px"><i></i>{html.escape(txt)}</div>')
        js+=[f"tl.fromTo('#tag{k}',{{x:-900}},{{x:0,duration:0.35,ease:'power3.out'}},{q(T)});",f"tl.to('#tag{k}',{{x:-900,duration:0.3}},{q(T+dd-0.35)});"]
    ED=cfg.get("end_dur",2.4); ES=DUR-ED
    hosts.append(f'<div class="endtag clip" id="endtag" data-start="{q(ES)}" data-duration="{ED}" data-track-index="8"><div class="et1">{html.escape(cfg.get("end_lines",CHANNEL["end_lines"])[0])}</div><div class="et2">{html.escape(cfg.get("end_lines",CHANNEL["end_lines"])[1])}</div></div>')
    js.append(f"tl.fromTo('#endtag',{{y:60,opacity:0}},{{y:0,opacity:1,duration:0.4,ease:'back.out(1.6)'}},{q(ES)});")
    hosts+=cfg.get("extra_hosts",[]); js+=cfg.get("extra_js",[])
    hosts.append(f'<div class="divider clip" data-start="0" data-duration="{DUR}" data-track-index="2" style="top:{divider_y-3}px"></div>')
    css=open(f"{W}/style.css").read()+cfg.get("extra_css","")
    doc=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"/><style>{css}</style></head><body>
<div id="stage" data-composition-id="short" data-start="0" data-duration="{DUR}" data-fps="{FPS}" data-width="1080" data-height="1920">
{chr(10).join(hosts)}
<script src="vendor/gsap.min.js"></script><script>(function(){{const tl=window.gsap.timeline({{paused:true}});
{chr(10).join(js)}
window.__timelines=window.__timelines||{{}};window.__timelines["short"]=tl;}})();</script></div></body></html>'''
    open(f"{W}/public/index.html","w").write(doc)
    env=dict(os.environ,PATH=NODE+":"+os.environ["PATH"],PRODUCER_BROWSER_GPU_MODE="hardware")
    subprocess.run(["npx","hyperframes","render","public","-o","overlay.mov","--format","mov","--fps","30","--workers","1","--quiet"],cwd=W,env=env,stdout=open(f"{W}/r.log","w"),stderr=subprocess.STDOUT)
    # final: loudnorm upsamples, so resample to 48 kHz (96 kHz squeezed into AAC sounds robotic)
    run("ffmpeg","-v","error","-y","-i",f"{W}/base.mp4","-i",f"{W}/overlay.mov","-filter_complex","[0:v][1:v]overlay=0:0:format=auto[v]","-map","[v]","-map","0:a","-c:v","libx264","-preset","slow","-crf","17","-pix_fmt","yuv420p","-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-c:a","aac","-b:a","256k","-af","loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000","-movflags","+faststart",f"{W}/comp.mp4")
    print(cfg["dir"],"DUR",DUR,"chunks",len(chunks))
    for c in chunks: print(f"  {c[0]['a']:.2f}"," ".join(wd["t"] for wd in c))
if __name__=="__main__":
    build(json.load(open(sys.argv[1])))
