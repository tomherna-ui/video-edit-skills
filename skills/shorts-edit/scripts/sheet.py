import sys, subprocess, tempfile, os
from PIL import Image, ImageDraw, ImageFont
src,out,step,off=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4])
dur=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",src]))
f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
TMP=os.path.join(tempfile.mkdtemp(),'s.png'); ims=[];t=0
while t<dur-0.5:
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(t),"-i",src,"-frames:v","1","-vf","scale=400:-1",TMP],check=True)
    im=Image.open(TMP).convert("RGB"); d=ImageDraw.Draw(im); d.rectangle((0,0,120,38),fill='black'); d.text((4,2),f'{t:.0f}s',font=f,fill='yellow'); ims.append(im); t+=step
w,h=ims[0].size; cols=8; rows=(len(ims)+cols-1)//cols
S=Image.new('RGB',(w*cols,h*rows)); [S.paste(im,((i%cols)*w,(i//cols)*h)) for i,im in enumerate(ims)]; S.save(out)
