# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
import re,base64,sys,glob,os,html
sys.path.insert(0,os.path.dirname(__file__)); import lutref
out=set()
for f in sys.argv[1:]:
    x=open(f).read()
    for v in re.findall(r'key="3" value="([^"]+)"',x):
        oz=base64.b64decode(html.unescape(v)).decode(errors="ignore")
        m=re.search(r"<dataValue>(.*?)</dataValue>",oz,re.S)
        if m:
            raw=lutref.dec(m.group(1)); s=re.findall(rb"[0-9a-f]{32}:[^\x00-\x1f]+",raw); out.update(t.decode(errors="ignore") for t in s)
for o in sorted(out): print(o)
