# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
# Tom's Apex grade v2 - built from the pro recipe: balance -> exposure (face) -> contrast -> saturation -> skin -> look. Bright & clean.
import numpy as np
W=np.array([.2126,.7152,.0722])
def lum(x): return x@W
def smooth(e0,e1,x): t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
def knee(x,k=0.85,top=0.97):            # soft highlight roll-off: never clip walls to 100
    return np.where(x>k,k+(top-k)*np.tanh((x-k)/(top-k)),x)
def ycc(x):
    y=lum(x); cb=(x[...,2]-y)/1.8556; cr=(x[...,0]-y)/1.5748; return y,cb,cr
def rgb(y,cb,cr):
    r=y+1.5748*cr; b=y+1.8556*cb; g=(y-.2126*r-.0722*b)/.7152; return np.stack([r,g,b],-1)
def hsv_hue(x):
    mx=x.max(-1); mn=x.min(-1); d=mx-mn+1e-9; r,g,b=x[...,0],x[...,1],x[...,2]
    h=np.where(mx==r,((g-b)/d)%6,np.where(mx==g,(b-r)/d+2,(r-g)/d+4))*60; return h, d/(mx+1e-9)
def grade(x,p):
    x=np.clip(x,0,1)*np.array(p["gain"])                          # 1 neutral balance (white wall -> R=G=B)
    x=np.clip(x*p["expo"]-p.get("black",0.0),0,None)               # 2 exposure from the face, black re-anchored
    x=x+p.get("toe",0.0)*(1-x)*(1-smooth(0.0,0.35,lum(x)))[...,None]   # lift the toe: black shirt keeps texture
    nl=p.get("neutral_lift",0.0)
    if nl:   # brighten low-saturation mid/high tones (white walls) without touching skin
        mx=x.max(-1); mn=x.min(-1); sat=(mx-mn)/(mx+1e-6); y=lum(x)
        m=(1-smooth(0.10,0.22,sat))*smooth(0.30,0.50,y)*(1-smooth(0.80,0.95,y))
        x=x*(1+nl*m)[...,None]
    x=knee(x)
    # 3 contrast: gentle S pivoted at 0.43 (S-Cinetone already has shadow contrast; keep shirt texture 3-8%)
    piv=0.43; c=p.get("contrast",1.08)
    y=lum(x)[...,None]; y2=np.where(y<piv,piv*(y/piv)**c,1-(1-piv)*((1-y)/(1-piv))**c)
    x=x*(y2/(y+1e-6)); x=np.clip(x,0,1)
    # 4 saturation +7%, tapered off above 80 IRE (clean walls) and below 5 IRE
    y=lum(x)[...,None]; sat=1+0.07*(1-smooth(0.80,0.95,y))*smooth(0.02,0.06,y)
    x=y+(x-y)*sat
    # blue/cyan monitor spill (hue 190-250) desaturated for rig setups
    if p.get("bluedesat",0):
        h,s=hsv_hue(np.clip(x,0,1)); m=(smooth(180,200,h)*(1-smooth(245,265,h)))[...,None]
        y=lum(x)[...,None]; x=y+(x-y)*(1-p["bluedesat"]*m)
    # 5 skin: compress hue toward the skin line (123 deg in CbCr) by 40%, ease saturation outliers; gold (~150+) protected
    Y,cb,cr=ycc(np.clip(x,0,1)); ang=np.degrees(np.arctan2(cr,cb)); ch=np.hypot(cb,cr)
    key=np.exp(-((ang-123)/18)**2)*smooth(0.02,0.05,ch)*(1-smooth(0.10,0.16,ch))*smooth(0.10,0.25,Y)
    na=ang+(123-ang)*0.40*key; ch2=ch+(np.clip(ch,0.04,0.10)-ch)*0.35*key
    x=rgb(Y,ch2*np.cos(np.radians(na)),ch2*np.sin(np.radians(na)))
    # 6 look: ~1.5% cool low shadows, ~1.5% warm upper mids; walls (>85 IRE) and skin left neutral; 40% strength
    y=lum(np.clip(x,0,1))[...,None]
    sh=(1-smooth(0.05,0.25,y)); mid=smooth(0.35,0.55,y)*(1-smooth(0.75,0.88,y))*(1-0.7*key[...,None])
    x=x+0.4*(sh*np.array([-0.012,0.0,0.015])+mid*np.array([0.015,0.004,-0.015]))
    return np.clip(x,0,1)
def write_cube(path,p,N=33,title="Tom's Apex"):
    g=np.linspace(0,1,N); b,gg,r=np.meshgrid(g,g,g,indexing='ij')
    y=grade(np.stack([r,gg,b],-1).reshape(-1,3),p)
    with open(path,"w") as f:
        f.write(f'TITLE "{title}"\nLUT_3D_SIZE {N}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
        for v in y: f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
