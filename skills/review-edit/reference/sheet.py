# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
import sys,glob
from PIL import Image,ImageDraw
files=sorted(sys.argv[3:]); cols=int(sys.argv[2]); W,H=(320,180) if sys.argv[1]=='land' else (135,240)
rows=(len(files)+cols-1)//cols; out=Image.new('RGB',(cols*W,rows*(H+16)),'white'); d=ImageDraw.Draw(out)
for i,f in enumerate(files):
    im=Image.open(f); im.thumbnail((W,H)); x,y=(i%cols)*W,(i//cols)*(H+16); out.paste(im,(x,y+16)); d.text((x+2,y+2),f.rsplit('/',1)[-1].split('.')[0],fill='black')
out.save(sys.argv[0].rsplit('/',1)[0]+'/sheet_%s.jpg'%sys.argv[1],quality=80)
