# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
# Tom's Apex grade v3 - gentle. v2 pushed exposure with linear gain (x1.15-1.55) and lifted the walls:
# faces hit the knee ("spotlight") and wall noise grew ~35%. v3 keeps the camera's exposure, never raises
# whites, and only lifts the mids a little with a power curve (1.0 stays 1.0, so nothing new clips).
import numpy as np, grade2 as g2
def grade(x,p):
    x=np.clip(x,0,1)*np.array(p["gain"]); x=np.clip(x,0,1)          # neutral balance (walls), as v2
    y=g2.lum(x)[...,None]; y2=y**(1/p.get("gamma",1.0))               # mid lift, endpoints fixed
    x=np.clip(x*(y2/(y+1e-6)),0,1)
    piv=0.45; c=p.get("contrast",1.04)                                 # very gentle S
    y=g2.lum(x)[...,None]; y2=np.where(y<piv,piv*(y/piv)**c,1-(1-piv)*((1-y)/(1-piv))**c)
    x=np.clip(x*(y2/(y+1e-6)),0,1)
    y=g2.lum(x)[...,None]; x=y+(x-y)*(1+0.05*(1-g2.smooth(0.80,0.95,y))*g2.smooth(0.02,0.06,y))   # sat +5%
    if p.get("bluedesat",0):
        h,s=g2.hsv_hue(np.clip(x,0,1)); m=(g2.smooth(180,200,h)*(1-g2.smooth(245,265,h)))[...,None]
        y=g2.lum(x)[...,None]; x=y+(x-y)*(1-p["bluedesat"]*m)
    Y,cb,cr=g2.ycc(np.clip(x,0,1)); ang=np.degrees(np.arctan2(cr,cb)); ch=np.hypot(cb,cr)   # skin line, 25%
    key=np.exp(-((ang-123)/18)**2)*g2.smooth(0.02,0.05,ch)*(1-g2.smooth(0.10,0.16,ch))*g2.smooth(0.10,0.25,Y)
    x=g2.rgb(Y,ch*np.cos(np.radians(ang+(123-ang)*0.25*key)),ch*np.sin(np.radians(ang+(123-ang)*0.25*key)))
    return np.clip(x,0,1)
def write_cube(path,p,N=33,title="Tom's Apex v3"):
    g=np.linspace(0,1,N); b,gg,r=np.meshgrid(g,g,g,indexing='ij')
    y=grade(np.stack([r,gg,b],-1).reshape(-1,3),p)
    with open(path,"w") as f:
        f.write(f'TITLE "{title}"\nLUT_3D_SIZE {N}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
        for v in y: f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
