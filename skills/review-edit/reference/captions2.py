# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
# Captions from the final voice track: term fixes, filler removal, <=38 chars, <=3.2 s, split at pauses and cuts
import json,re,os
S=os.path.dirname(os.path.abspath(__file__)); r=json.load(open(f"{S}/tx/timeline_v6.json"))
W=[[max(w['start'],w['end']-0.45),w['end'],w['word'].strip()] for s in r['segments'] for w in s['words'] if w['word'].strip()]   # whisper stretches words over pauses
norm=lambda t: re.sub(r"[^\w$'-]","",t.lower())
# multi-word fixes: (lower-case token pattern, replacement text)
FIX=[("okay tom here",["G'day,","Tom","here"]),("asset tech",["Asetek"]),("pagnon imports",["Pagnian","Imports"]),("pagnon",["Pagnian"]),("boosted 5",["BOOSTED5"]),("boosted media",["Boosted","Media"]),
 ("positioning holders",["position","encoders."]),("what about this wheel",["when","you","buy","this","wheel,"]),("this was designed",["this","wheel","is","designed"]),
 ("la prima 40",["La","Prima,","Forte"]),("he obviously comes without the room",["it","obviously","comes","without","the","rim."]),("this will to",["this","wheel","to"]),
 ("pretty conclusion",["pretty","budget.","Conclusion"]),("this will is",["this","wheel","is"]),("they're their",["they're","our"]),("sim sports",["SimSports"]),("pagnian imports",["Pagnian","Imports"]),("this theorem",["this","wheel"]),("you when you buy",["when","you","buy"]),
 ("essatex quick",["Asetek","quick"]),("race hub",["RaceHub"]),("two gears",["two","gear","paddles."])]
SINGLE={"acetech":"Asetek","asetec":"Asetek","acetec":"Asetek","ascetek":"Asetek","assetek":"Asetek","asetek":"Asetek","i":"I","i'm":"I'm","i've":"I've","i'll":"I'll",
 "rgb":"RGB","leds":"LEDs","led":"LED","usb":"USB","gt":"GT","simsports":"SimSports","non-clickable":"non-clickable","high-end":"high-end"}
DROP={"uh","um","umm","uhh"}
out=[]; i=0
while i<len(W):
    hit=None
    for pat,rep in FIX:
        p=pat.split()
        if [norm(w[2]) for w in W[i:i+len(p)]]==p: hit=(len(p),rep); break
    if hit:
        n,rep=hit; seg=W[i:i+n]; a,b=seg[0][0],seg[-1][1]; step=(b-a)/len(rep)
        out+=[[a+k*step,a+(k+1)*step,t] for k,t in enumerate(rep)]; i+=n; continue
    t=W[i][2]; k=norm(t)
    if k in DROP: i+=1; continue
    if k in SINGLE: t=re.sub(re.escape(k),SINGLE[k],t,flags=re.I) if k not in ("i","i'm","i've","i'll") else SINGLE[k]+t[len(k):] if t.lower().startswith(k) else SINGLE[k]
    t=t.replace("non -clickable","non-clickable").replace(" -","-")
    out.append([W[i][0],W[i][1],t]); i+=1
# fix tokens like "non" "-clickable" / "high" "-end" that whisper splits
j=0
while j<len(out)-1:
    if out[j+1][2].startswith("-"): out[j][2]+=out[j+1][2]; out[j][1]=out[j+1][1]; del out[j+1]
    else: j+=1
# cut points on the timeline (a caption never spans an edit)
C=json.load(open(f"{S}/cut2.json")); cuts=[]; T=0
for p in C["P"]: T+=round(p[4]*25)-round(p[3]*25); cuts.append(T/25)
caps=[]; cur=[]
def flush():
    if cur: caps.append([cur[0][0],cur[-1][1]," ".join(w[2] for w in cur)])
for w in out:
    if cur:
        txt=" ".join(x[2] for x in cur)+" "+w[2]
        gap=w[0]-cur[-1][1]; span=w[1]-cur[0][0]
        if len(txt)>38 or span>3.2 or gap>0.45 or re.search(r"[.?!]$",cur[-1][2]):
            flush(); cur=[]
    cur.append(w)
flush()
m=[]
for c in caps:
    if m and (len(c[2])<=4 or len(m[-1][2])<=4) and c[0]-m[-1][1]<0.6 and len(m[-1][2])+len(c[2])<44: m[-1][1]=c[1]; m[-1][2]+=" "+c[2]
    else: m.append(c)
caps=m
# sentence case
prev_end=True
for c in caps:
    if prev_end or c[0]==caps[0][0]: c[2]=c[2][0].upper()+c[2][1:]
    prev_end=bool(re.search(r"[.?!]$",c[2]))
caps[-1][2]=caps[-1][2][0].upper()+caps[-1][2][1:]
for k in range(len(caps)):
    nxt=caps[k+1][0] if k+1<len(caps) else caps[k][1]+1
    caps[k][1]=min(caps[k][1]+0.25,nxt-0.04)
json.dump(caps,open(f"{S}/captions_v7.json","w"),indent=0)
def tc(t): h=int(t//3600); m=int(t%3600//60); s=t%60; return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s-int(s))*1000)):03d}".replace(",1000",",999")
srt="\n".join(f"{k+1}\n{tc(a)} --> {tc(b)}\n{t}\n" for k,(a,b,t) in enumerate(caps))
open("<PROJECT>/Reviews/Edits/La Prima Review v7 captions.srt","w").write(srt)
print(len(caps),"captions")
for a,b,t in caps: print(f"{a:7.2f} {t}")
