import sys, subprocess, tempfile, os
from PIL import Image, ImageDraw, ImageFont
src,out,a,b,step=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5])
f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
TMP=os.path.join(tempfile.mkdtemp(),'s.png'); ims=[];t=a
while t<=b:
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(t),"-i",src,"-frames:v","1","-vf","crop=1600:1080:0:0,scale=480:-1",TMP],check=True)
    im=Image.open(TMP).convert("RGB"); d=ImageDraw.Draw(im); d.rectangle((0,0,110,38),fill='black'); d.text((4,2),f'{t:.0f}s',font=f,fill='yellow'); ims.append(im); t+=step
w,h=ims[0].size; cols=6; rows=(len(ims)+cols-1)//cols
S=Image.new('RGB',(w*cols,h*rows)); [S.paste(im,((i%cols)*w,(i//cols)*h)) for i,im in enumerate(ims)]; S.save(out)
