# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
# Frame-exact preview: video pieces with exact frame counts, one continuous audio track, b-roll in one overlay pass
import json,subprocess,os,numpy as np,wave
S=os.path.dirname(os.path.abspath(__file__)); C=json.load(open(f"{S}/cut2.json"))
D=f"{S}/pv4"; os.makedirs(D,exist_ok=True); W,H=960,540; Z=C["ZOOM"]; FPS=25; SLO=C.get("SLOMO",0.5); AR=48000; SPF=AR//FPS
F=lambda v: round(v*FPS)
LJ=json.load(open("<SCRATCH>/grade/fcp_luts.json"))
PROC="<MEDIA>/La Prima review media/20261012_{} destriped.mov"
def src(c): return PROC.format(c) if c in ("C0094","C0106") else C["CAM"].format(c)
def gl(c):
    k=LJ["SET"].get(c); return f",lut3d=file={S}/luts/{k}.cube:interp=tetrahedral" if k else ""
def zf(c,z):
    if not z: return f"scale={W}:{H}"
    Z=C["FREEZE_ZOOM"] if z==2 else C["ZOOM"]
    fx,fy=C["FACE"][c]; return f"crop=iw/{Z}:ih/{Z}:iw*{fx*(1-1/Z):.4f}:ih*{fy*(1-1/Z):.4f},scale={W}:{H}"
def pcm(path,rate):
    return np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",path,"-ac","1","-ar",str(rate),"-f","f32le","-"]),np.float32)
dji={k:pcm(f"<PROJECT>/Audio/DJI Mic/2026-10-12 La Prima review/cleaned/{v} EQ.wav",AR) for k,v in C["DJI"].items()}
camA={}
parts=[]; A=[]; CAMTRK=[]; GAIN=json.load(open(f"{S}/clipgain.json"))
for i,(sec,c,k,a,b,br,z) in enumerate(C["P"]):
    fa,fb=F(a),F(b); n=fb-fa; vin=F(a-C["OFF"][c])   # same frame maths as the FCPXML
    out=f"{D}/v{i:03d}.mp4"; parts.append(out)
    if k=="SFX":   # freeze the last frame of the previous piece, record scratch, then silence
        if not os.path.exists(out):
            ORL=f"{S}/local/oris.mov"
            subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{(vin-1)/FPS:.4f}","-i",src(c),"-i",ORL,"-filter_complex",
                f"[0:v]{zf(c,z)}{gl(c)},setsar=1,fps={FPS},loop=loop={n}:size=1,trim=end_frame={n}[b];[1:v]scale=500:130,format=yuva420p,setpts=PTS-STARTPTS+0.2/TB[o];[b][o]overlay=230:324:eof_action=pass[v]",
                "-map","[v]","-frames:v",str(n),"-an","-c:v","libx264","-preset","veryfast","-crf","27","-g","50",out],check=True)
        sc=pcm(C["SCRATCH"],AR)[:n*SPF] if C["SCRATCH"] else np.zeros(0); A.append(np.concatenate([sc,np.zeros(n*SPF-len(sc))])); CAMTRK.append(np.zeros(n*SPF)); continue
    if not os.path.exists(out):
        subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{vin/FPS:.4f}","-i",src(c),"-vf",f"{zf(c,z)}{gl(c)},setsar=1,fps={FPS}",
            "-frames:v",str(n),"-an","-c:v","libx264","-preset","veryfast","-crf","27","-g","50",out],check=True)
    seg=dji[k][fa*SPF:fa*SPF+n*SPF].copy()*10**(GAIN[i]/20); f=min(len(seg)//2,240)
    seg[:f]*=np.linspace(0,1,f); seg[-f:]*=np.linspace(1,0,f); A.append(seg)
    if c not in camA: camA[c]=pcm(C["CAM"].format(c),AR)   # scratch audio from the original (destriped has none)
    CAMTRK.append(camA[c][vin*SPF:vin*SPF+n*SPF])
# end card: 8 s, no voice
ec=f"{D}/endcard.mp4"; parts.append(ec)
if not os.path.exists(ec):
    subprocess.run(["ffmpeg","-v","error","-y","-i","<PROJECT>/Reviews/Edits/graphics/Tom's Apex end card 4K.mp4","-vf",f"scale={W}:{H},setsar=1,fps={FPS}","-an","-c:v","libx264","-preset","veryfast","-crf","24","-g","50",ec],check=True)
A.append(np.zeros(8*AR)); CAMTRK.append(np.zeros(8*AR))
aud=np.concatenate(A); cam=np.concatenate(CAMTRK)
def wr(p,x):
    w=wave.open(p,"wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(AR); w.writeframes((np.clip(x,-1,1)*32767).astype(np.int16).tobytes()); w.close()
wr(f"{D}/dji.wav",aud); wr(f"{D}/cam.wav",cam)
subprocess.run(["python3",f"{S}/music.py",S],check=True)
w=wave.open(f"{S}/music_bed.wav"); mb=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float).reshape(-1,2)/32768
mix=np.stack([aud,aud],1)[:len(mb)]+mb[:len(aud)]
w=wave.open(f"{D}/mix.wav","wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(AR); w.writeframes((np.clip(mix,-1,1)*32767).astype(np.int16).tobytes()); w.close()
open(f"{D}/list.txt","w").write("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{D}/list.txt","-c","copy",f"{D}/aroll.mp4"],check=True)
open(f"{D}/nframes","w").write(str(sum(F(p[4])-F(p[3]) for p in C["P"])+200))
subprocess.run(["python3",f"{S}/cap_track.py"],check=True)
PC=f"{S}/local/pricecard.mov"
cmd=["ffmpeg","-v","error","-y","-i",f"{D}/aroll.mp4","-i",f"{D}/mix.wav"]; fg="[0:v]null[v0]"; last="v0"
for j,(bc,bi,t0,t1) in enumerate(C["BR"]):
    cmd+=["-ss",f"{bi/FPS:.4f}","-t",f"{(t1-t0)/FPS*SLO+0.5:.3f}","-i",C["CAM"].format(bc)]
    fg+=f";[{j+2}:v]scale={W}:{H}{gl(bc)},setsar=1,fps={FPS},setpts=PTS/{SLO},minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,trim=end_frame={t1-t0},setpts=PTS-STARTPTS+{t0}/({FPS}*TB)[b{j}];[{last}][b{j}]overlay=eof_action=pass[v{j+1}]"; last=f"v{j+1}"
nb=len(C["BR"])+2
FZ=json.load(open(f"{S}/freeze.json"))["freeze"]
OR=f"{S}/local/oris.mov"
cmd+=["-i",PC,"-i",f"{D}/caps.mov"]
fg+=f";[{nb}:v]scale=375:220,format=yuva420p,setpts=PTS-STARTPTS+27.45/TB[pc];[{last}][pc]overlay=607:27:eof_action=pass[vp];[vp][{nb+1}:v]overlay=0:0:eof_action=pass[vc]"; last="vc"
cmd+=["-filter_complex",fg,"-map",f"[{last}]","-map","1:a","-c:v","libx264","-preset","veryfast","-crf","26","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar","48000","-c:a","aac","-b:a","160k","-shortest",f"{S}/preview_v9.mp4"]
subprocess.run(cmd,check=True)
print("frames planned",sum(F(p[4])-F(p[3]) for p in C["P"]),"audio s",round(len(aud)/AR,3),"DONE")
