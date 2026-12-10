import sys, json, mlx_whisper
model=sys.argv[1]
for f in sys.argv[2:]:
    r=mlx_whisper.transcribe(f,path_or_hf_repo=model,word_timestamps=True,language="en",condition_on_previous_text=False)
    out=f.rsplit(".",1)[0]+(".json" if "turbo" in model else ".v3.json")
    json.dump(dict(segments=[dict(start=s["start"],end=s["end"],text=s["text"],words=[dict(word=w["word"],start=w["start"],end=w["end"]) for w in s.get("words",[])]) for s in r["segments"]]),open(out,"w"))
    print("done",out)
