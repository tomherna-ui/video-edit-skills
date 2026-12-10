import json, subprocess
def merge(pieces,name):
    parts=[];segs=[];off=0.0;offs=[]
    for k,(n,a,b) in enumerate(pieces):
        out=f"{name}_{k}.mp4"; parts.append(out); offs.append(round(off,3))
        subprocess.run(["ffmpeg","-v","error","-y","-ss",str(a),"-to",str(b),"-i",f"{n}.mp4","-c:v","libx264","-preset","fast","-crf","12","-r","60","-c:a","aac","-b:a","256k",out],check=True)
        r=json.load(open(f"{n}.json"))
        for s in r["segments"]:
            ws=[dict(w,start=w["start"]-a+off,end=min(w["end"],b)-a+off) for w in s["words"] if a<=w["start"]<b-0.05]
            if ws: segs.append(dict(start=ws[0]["start"],end=ws[-1]["end"],text="",words=ws))
        off+=b-a
    open(f"{name}.txt","w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{name}.txt","-c","copy",f"{name}.mp4"],check=True)
    json.dump(dict(segments=segs),open(f"{name}.json","w"))
    return offs, round(off,3)
