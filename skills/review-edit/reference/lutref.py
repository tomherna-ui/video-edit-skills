# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
# Build Final Cut's Custom LUT "LUT" param value (key 3) for a registered LUT: "<fcp hash>:<name>"
import re,base64,plistlib,struct
STD="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"; AL="*-0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
def dec(dv):
    t=dv.translate(str.maketrans(AL,STD)); t+="="*(-len(t)%4); return base64.b64decode(t)
def enc(raw):
    return base64.b64encode(raw).decode().rstrip("=").translate(str.maketrans(STD,AL))
def raw_for(ref, like_raw):
    # rebuild the archived string, keeping Apple's exact binary layout by patching the template archive
    s=like_raw; start=s.index(b"bplist00"); n=struct.unpack(">Q",s[:8])[0]; bp=s[start:start+n]
    obj=plistlib.loads(bp); obj['$objects'][1]=ref
    new=plistlib.dumps(obj,fmt=plistlib.FMT_BINARY,sort_keys=False)
    return struct.pack(">Q",len(new))+s[8:start]+new+s[start+n:]
def param_value(ref, template_value):
    oz=base64.b64decode(template_value).decode()
    dv=re.search(r"<dataValue>(.*?)</dataValue>",oz,re.S).group(1)
    newdv=enc(raw_for(ref,dec(dv)))
    return base64.b64encode(oz.replace(dv,newdv).encode()).decode()
