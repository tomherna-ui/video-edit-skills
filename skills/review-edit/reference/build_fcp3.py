# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
import json,os,subprocess,urllib.parse
import lutref
LJ=json.load(open("<SCRATCH>/grade/fcp_luts.json"))
LUTV={k:lutref.param_value(v,LJ["TEMPLATE"]) for k,v in LJ["REF"].items()}
def lut(clip):   # Final Cut Custom LUT effect for this clip's lighting setup
    k=LJ["SET"].get(clip)
    return f'<filter-video ref="rlut" name="Custom LUT"><param name="LUT" key="3" value="{LUTV[k]}"/><param name="Input" key="100/101" value="0 (Rec. 709)"/><param name="Output" key="100/102" value="0 (Rec. 709)"/></filter-video>' if k else ''
from xml.sax.saxutils import escape
S=os.path.dirname(os.path.abspath(__file__)); C=json.load(open(f"{S}/cut2.json"))
R="<PROJECT>/Reviews/"
VER=os.environ.get("VER","v16"); OUT=R+f"Edits/La Prima Review {VER}.fcpxml"
FPS=25; Z=C["ZOOM"]; SLO=C["SLOMO"]
F=lambda v: round(v*FPS)
def ts(n):
    n=round(n); return f"{n}/{FPS}s" if n%FPS else f"{n//FPS}s"
dur={}
def d(p):
    if p not in dur:
        q=p
        if "La Prima (Sony)" in p: q="/Volumes/Untitled/PRIVATE/M4ROOT/CLIP/"+os.path.basename(p)   # same file; iCloud copy may be offloaded
        dur[p]=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",q]))
    return dur[p]
assets={}
def asset(p,video):
    if p not in assets: assets[p]=(f"r{len(assets)+2}",video)
    return assets[p][0]
PROC="<MEDIA>/La Prima review media/20261012_{} destriped v2.mov"   # v2 = moving-band destripe (destripe2.py)
NOAUDIO=set()
def cam(c):
    if c in ("C0092","C0094","C0106"): NOAUDIO.add(PROC.format(c)); return PROC.format(c)
    return "<PROJECT>/Reviews/Footage/2026-10-12 La Prima (Sony)/20261012_{}.MP4".format(c)   # off the SD card (Tom, 2026-10-13)
dji=lambda k: "<MEDIA>/La Prima review media/"+f"{C['DJI'][k]} EQ.wav"
# spine pieces with timeline start, so b-roll can attach to whichever piece it starts in
GAIN=json.load(open(f"{S}/clipgain.json")); pieces=[]; T=0
for sec,c,k,m0,m1,_,z in C["P"]:
    n=F(m1)-F(m0); pieces.append((T,n,sec,c,k,m0,z,F(m0-C["OFF"][c]))); T+=n
broll={i:[] for i in range(len(pieces))}
for bc,bi,t0,t1 in C["BR"]:
    i=max(j for j,p in enumerate(pieces) if p[0]<=t0); broll[i].append((bc,bi,t0,t1))
spine=[]; seen=set()
for i,(T0,n,sec,c,k,m0,z,vin) in enumerate(pieces):
    inner=[]
    if k=="SFX":   # freeze frame (timeMap hold on the previous piece's last frame) + record scratch
        X=vin-1; FZ=C["FREEZE_ZOOM"]; fx,fy=C["FACE"][c]; qx,qy=(fx-0.5)*177.78,(0.5-fy)*100
        spine.append(f'<asset-clip ref="{asset(cam(c),True)}" offset="{ts(T0)}" name="Freeze · record scratch" start="0s" duration="{ts(n)}" tcFormat="NDF" audioRole="effects">'
            f'<timeMap><timept time="0s" value="{ts(X)}" interp="linear"/><timept time="{ts(n)}" value="{ts(X)}" interp="linear"/></timeMap>'
            f'<adjust-transform position="{qx*(1-FZ):.3f} {qy*(1-FZ):.3f}" scale="{FZ} {FZ}"/><adjust-volume amount="-96dB"/>'
            +(f'<asset-clip ref="{asset(C["SCRATCH"],False)}" lane="-1" offset="0s" name="record scratch" start="0s" duration="24/25s" audioRole="effects"/>' if C["SCRATCH"] else '')+
            f'<marker start="0s" duration="1/25s" value="Record scratch"/></asset-clip>')
        continue
    if z:
        fx,fy=C["FACE"][c]; qx,qy=(fx-0.5)*177.78,(0.5-fy)*100
        inner.append(f'<adjust-transform position="{qx*(1-Z):.3f} {qy*(1-Z):.3f}" scale="{Z} {Z}"/>')
    inner.append('<adjust-volume amount="-96dB"/>')
    inner.append(f'<asset-clip ref="{asset(dji(k),False)}" lane="-1" offset="{ts(vin)}" name="{C["DJI"][k]}" start="{ts(F(m0))}" duration="{ts(n)}" audioRole="dialogue"><adjust-volume amount="{GAIN[i]:+.1f}dB"/></asset-clip>')
    for bc,bi,t0,t1 in broll[i]:
        p=cam(bc); full=F(d(p))          # retime the whole asset to SLO speed with optical flow
        tm=f'<timeMap frameSampling="optical-flow"><timept time="0s" value="0s" interp="linear"/><timept time="{ts(full/SLO)}" value="{ts(full)}" interp="linear"/></timeMap>'
        inner.append(f'<asset-clip ref="{asset(p,True)}" lane="1" offset="{ts(vin+t0-T0)}" name="{bc} (b-roll {int(SLO*100)}%)" start="{ts(bi/SLO)}" duration="{ts(t1-t0)}" tcFormat="NDF" audioRole="effects">{tm}<adjust-volume amount="-96dB"/>{lut(bc)}</asset-clip>')
    if sec not in seen:
        inner.append(f'<marker start="{ts(vin)}" duration="1/25s" value="{escape(sec)}"/>'); seen.add(sec)
    spine.append(f'<asset-clip ref="{asset(cam(c),True)}" offset="{ts(T0)}" name="{c} · {escape(sec)}" start="{ts(vin)}" duration="{ts(n)}" tcFormat="NDF" audioRole="effects">'+"".join(inner)+'</asset-clip>')
END=200
MB="<MEDIA>/La Prima review media/La Prima Review v10 music bed.wav"; EC="<MEDIA>/La Prima review media/Tom's Apex end card 4K.mp4"
mb=f'<asset-clip ref="{asset(MB,False)}" lane="-2" offset="{ts(pieces[0][7])}" name="Music bed (ducked, record stop)" start="0s" duration="{ts(T+END)}" audioRole="music"/>'
spine[0]=spine[0].replace('audioRole="effects">','audioRole="effects">'+'@@MB@@',1)
spine[0]=spine[0].replace('@@MB@@','',1)
# connected clips must follow adjustments: insert before the first marker or at the end of the first clip
i=spine[0].rfind('</asset-clip>'); j=spine[0].find('<marker'); k=j if j!=-1 else i
spine[0]=spine[0][:k]+mb+spine[0][k:]
# price card (transparent ProRes) top-right, and captions, attached to the spine clip they start in
from xml.sax.saxutils import escape as esc
PC="<MEDIA>/La Prima review media/Price card - La Prima (full frame 4K).mov"
def attach(t_frames,xml_fn):
    i=max(j for j,p in enumerate(pieces) if p[0]<=t_frames); T0,_,_,_,kk,_,_,vin=pieces[i]
    base=0 if kk=="SFX" else vin            # the freeze clip's local time starts at 0 (timeMap hold)
    x=xml_fn(base+t_frames-T0); s=spine[i]; k=s.find('<marker'); k=k if k!=-1 else s.rfind('</asset-clip>')
    spine[i]=s[:k]+x+s[k:]
OR="<MEDIA>/La Prima review media/Or is it - overlay (full frame 4K).mov"; FZ=json.load(open(f"{S}/freeze.json"))["freeze"]
attach(round((FZ+0.2)*FPS),lambda off: f'<asset-clip ref="{asset(OR,True)}" lane="3" offset="{ts(off)}" name="OR IS IT" start="0s" duration="{ts(35)}" tcFormat="NDF"/>')
# animated overlays (ov/jobs.json, rendered by ov/render.mjs): chapter tags lane 5, glitch lane 6, the rest lane 3
OVD="<MEDIA>/La Prima review media/overlays/"
OVJ=json.load(open(f"{S}/../ov/jobs.json")); OVS=set()
for j in OVJ:
    p=OVD+f"OV {j['id']}.mov"; OVS.add(p); ln={"tag":5,"glitch":6}.get(j["type"],3)
    attach(round(j["at"]*FPS),lambda off,p=p,j=j,ln=ln: f'<asset-clip ref="{asset(p,True)}" lane="{ln}" offset="{ts(off)}" name="{j["id"]}" start="0s" duration="{ts(round(j["dur"]*FPS))}" tcFormat="NDF"/>')
caps=json.load(open(f"{S}/captions_v9.json")) if os.environ.get("CAPS") else []   # Tom 2026-10-13: no captions, overlays only
for k,(a,b2,txt) in enumerate(caps):
    fa=round(a*FPS); n=max(1,round(b2*FPS)-fa)
    attach(fa,lambda off,txt=txt,n=n,k=k: f'<caption lane="4" offset="{ts(off)}" name={json.dumps(txt[:40])} duration="{ts(n)}" role="SRT?captionFormat=SRT.en"><text placement="bottom"><text-style ref="cs{k}">{esc(txt)}</text-style></text><text-style-def id="cs{k}"><text-style font=".SF NS" fontSize="13" fontFace="Regular" fontColor="1 1 1 1" backgroundColor="0 0 0 0"/></text-style-def></caption>')
# grade: the setup's Custom LUT on every spine clip, last child (after markers, per the DTD)
for i,p in enumerate(pieces):
    c=p[3]; s=spine[i]; k=s.rfind('</asset-clip>'); spine[i]=s[:k]+lut(c)+s[k:]
spine.append(f'<asset-clip ref="{asset(EC,True)}" offset="{ts(T)}" name="End card" start="0s" duration="{ts(END)}" tcFormat="NDF"/>')
T+=END
res=['<effect id="rlut" name="Custom LUT" uid="FxPlug:14B39AEF-607D-42DF-98DD-DB3DD345E925"/>','<format id="r1" name="FFVideoFormat3840x2160p25" frameDuration="1/25s" width="3840" height="2160" colorSpace="1-1-1 (Rec. 709)"/>','<format id="ror" frameDuration="1/25s" width="2000" height="520" colorSpace="1-1-1 (Rec. 709)"/>','<format id="rpc" frameDuration="1/25s" width="1500" height="880" colorSpace="1-1-1 (Rec. 709)"/>']
for p,(i,v) in assets.items():
    u="file://"+urllib.parse.quote(p); n=F(d(p)); nm=os.path.basename(p).rsplit(".",1)[0]
    ch=2 if ("music bed" in p) else 1
    if p==OR: res.append(f'<asset id="{i}" name="{nm}" start="0s" duration="{ts(n)}" hasVideo="1" format="ror"><media-rep kind="original-media" src="{u}"/></asset>')
    elif p==PC: res.append(f'<asset id="{i}" name="{nm}" start="0s" duration="{ts(n)}" hasVideo="1" format="rpc"><media-rep kind="original-media" src="{u}"/></asset>')
    elif p in OVS or p==EC: res.append(f'<asset id="{i}" name="{nm}" start="0s" duration="{ts(n)}" hasVideo="1" format="r1"><media-rep kind="original-media" src="{u}"/></asset>')
    elif v and p in NOAUDIO: res.append(f'<asset id="{i}" name="{nm}" start="0s" duration="{ts(n)}" hasVideo="1" format="r1"><media-rep kind="original-media" src="{u}"/></asset>')
    elif v: res.append(f'<asset id="{i}" name="{nm}" start="0s" duration="{ts(n)}" hasVideo="1" format="r1" hasAudio="1" audioSources="1" audioChannels="2" audioRate="48000"><media-rep kind="original-media" src="{u}"/></asset>')
    else: res.append(f'<asset id="{i}" name="{nm}" start="0s" duration="{ts(n)}" hasAudio="1" audioSources="1" audioChannels="{ch}" audioRate="48000"><media-rep kind="original-media" src="{u}"/></asset>')
open(OUT,"w").write(f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE fcpxml>
<fcpxml version="1.11">
<resources>
{chr(10).join(res)}
</resources>
<library>
<event name="La Prima Review">
<project name="La Prima Review {VER}">
<sequence format="r1" duration="{ts(T)}" tcStart="0s" tcFormat="NDF" audioLayout="stereo" audioRate="48k">
<spine>
{chr(10).join(spine)}
</spine>
</sequence>
</project>
</event>
</library>
</fcpxml>
''')
print("written",OUT,T/FPS,"s")
