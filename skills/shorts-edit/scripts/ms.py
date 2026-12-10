# shared builder: merge pieces -> cfg -> make_short
import sys, json, os, importlib.util
P=os.getcwd()   # run from the batch folder; clips live in ./clips
T=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,T); import merge as M, make_short as MS
CSS='''
.stamp{left:0;width:1080px;top:1180px;text-align:center}
.stamp div{display:inline-block;font-family:"Saira C";font-weight:900;font-style:italic;font-size:88px;line-height:1.02;color:#fff;background:#d4161b;padding:10px 30px;border:6px solid #fff;transform:rotate(-6deg);}
.stamp2{top:760px}
.stamp2 div{background:#0b0b0d;color:#ff3b3b;border-color:#ff3b3b;font-size:96px}
.stampTop{top:690px}
'''
def short(name, folder, pieces, hook, tags=(), stamps=(), bleeps=(), fix=None, skip=(), extra_css="", extra_hosts=(), extra_js=(), repl=None, **kw):
    # pieces: [(clip, a, b)], times in clip-local seconds; tags/stamps/bleeps: (piece_idx, local_t, ...)
    W=os.path.join(os.path.expanduser(os.environ.get("SHORTS_OUT","~/Movies/Shorts")),folder); os.makedirs(W,exist_ok=True)
    os.chdir(f"{P}/clips")
    offs,dur=M.merge([(n,a,b) for n,a,b in pieces], f"{P}/clips/m_{name}")
    import align as AL; print('aligned', AL.align(f"{P}/clips/m_{name}.mp4", f"{P}/clips/m_{name}.json"), 'words')
    repl={**MS.CHANNEL.get("name_fixes",{}),**(repl or {})}   # e.g. {"Rhys":"Reece"}: Whisper misspells names
    if repl:
        tj=f"{P}/clips/m_{name}.json"; d=json.load(open(tj))
        for sg in d["segments"]:
            for w in sg["words"]:
                k=w["word"].strip()
                if k in repl: w["word"]=" "+repl[k]
        json.dump(d,open(tj,"w"))
    g=lambda i,t: round(offs[i]+t-pieces[i][1],3)
    hosts=list(extra_hosts); js=list(extra_js)
    for k,(i,t,d,txt,cls) in enumerate(stamps):
        T0=g(i,t); sid=f"st{k}"
        hosts.append(f'<div class="stamp {cls} clip" id="{sid}" data-start="{T0}" data-duration="{d}" data-track-index="{10+k}"><div>{txt}</div></div>')
        js.append(f"tl.fromTo('#{sid} div',{{scale:2.6,opacity:0}},{{scale:1,opacity:1,duration:0.28,ease:'back.out(2)'}},{T0});")
    cfg=dict(dir=W, src=f"{P}/clips/m_{name}.mp4", layout=kw.pop("layout","std"), segs=[[0.0,dur]],
             bleeps=[[g(i,a),g(i,b)] for i,a,b in bleeps], tx=f"{P}/clips/m_{name}.json", fix=fix or {},
             skip=[[g(i,a),g(i,b)] for i,a,b in skip], hook=hook, tags=[[txt,g(i,t),d] for i,t,d,txt in tags],
             extra_css=CSS+extra_css, extra_hosts=hosts, extra_js=js, **kw)
    json.dump(cfg,open(f"{P}/cfg_{name}.json","w"))
    MS.build(cfg)
    return offs,dur
