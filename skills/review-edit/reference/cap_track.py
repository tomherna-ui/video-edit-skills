# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
# Transparent caption track for the preview: white text, dark outline + shadow, no box (Tom's caption style)
import json,subprocess,os,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
S=os.path.dirname(os.path.abspath(__file__)); caps=json.load(open(f"{S}/captions_v9.json"))
W,H,FPS=960,540,25; total=int(open(f"{S}/pv4/nframes").read())
font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf",30)
def render(t):
    im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    tw=d.textlength(t,font=font); x=(W-tw)/2; y=H-62
    sh=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(sh).text((x+2,y+3),t,font=font,fill=(0,0,0,170)); sh=sh.filter(ImageFilter.GaussianBlur(2.5))
    im=Image.alpha_composite(im,sh); d=ImageDraw.Draw(im); d.text((x,y),t,font=font,fill=(255,255,255,255),stroke_width=2,stroke_fill=(0,0,0,230))
    return np.asarray(im).tobytes()
blank=bytes(W*H*4); frames=[None]*total
for k,(a,b,t) in enumerate(caps):
    img=render(t)
    for f in range(round(a*FPS),min(total,round(b*FPS))): frames[f]=img
p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgba","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","qtrle",f"{S}/pv4/caps.mov"],stdin=subprocess.PIPE)
for f in frames: p.stdin.write(f or blank)
p.stdin.close(); p.wait(); print("caption track",total,"frames")
