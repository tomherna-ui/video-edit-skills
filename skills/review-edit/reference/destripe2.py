# REFERENCE from a real edit (the La Prima review). Paths, clip names and edit lists are that project's:
# copy, then adapt <PROJECT>/<MEDIA>/<SCRATCH> and the lists. See SKILL.md for what each step does.
# Moving-band destripe (v2). The LED flicker bands drift over tens of seconds, so a single static
# profile (destripe.py) helped some frames and worsened others. Here the row-gain ripple is measured
# on every frame from flat background pixels, smoothed over ~1 s, and divided out of the luma.
#   python3 destripe2.py <src> <dst>        (env BR = HEVC bitrate, default 60M; ANALYSE_ONLY=1 stops after pass 1)
import numpy as np,subprocess,sys,os
from scipy.ndimage import uniform_filter1d, gaussian_filter1d
src,dst=sys.argv[1],sys.argv[2]; W,H=3840,2160; SW=960
# pass 1: per-frame row profile from a 960-wide luma copy
dec=subprocess.Popen(["ffmpeg","-v","error","-i",src,"-vf",f"scale={SW}:{H}:flags=area,format=gray","-f","rawvideo","-"],stdout=subprocess.PIPE)
G=[]
while True:
    b=dec.stdout.read(SW*H)
    if len(b)<SW*H: break
    y=np.frombuffer(b,np.uint8).reshape(H,SW).astype(np.float32)
    v=uniform_filter1d(y,61,axis=0,mode='nearest')                       # vertical shading
    r=y/np.maximum(v,1)
    gx=np.abs(np.diff(y,axis=1,append=y[:,-1:])); gy=np.abs(v-uniform_filter1d(y,9,axis=0,mode='nearest'))
    m=(y>90)&(y<245)&(uniform_filter1d(gx,15,axis=1)<2.0)&(gy<3.0)     # flat, bright, unclipped
    cnt=m.sum(1); s=np.where(m,r,0).sum(1)
    g=np.where(cnt>40,s/np.maximum(cnt,1),np.nan); G.append(g)
G=np.array(G); print("frames",len(G),"rows with data %.0f%%"%(100*np.isfinite(G).mean()))
# fill gaps, keep only the ripple, smooth in time (bands are stable within ~1 s)
idx=np.arange(H)
for i,g in enumerate(G):
    ok=np.isfinite(g); G[i]=np.interp(idx,idx[ok],g[ok]) if ok.sum()>200 else 1.0
G=G/uniform_filter1d(G,61,axis=1,mode='nearest')
G=gaussian_filter1d(G,6,axis=0,mode='nearest')
G=np.clip(G,0.97,1.03).astype(np.float32)
np.save(dst+".rows.npy",G)
print("ripple before (median per-frame std) %.3f%%"%(100*np.median(G.std(1))))
if os.environ.get("ANALYSE_ONLY"): sys.exit()
# pass 2: divide each frame's luma rows by that frame's ripple
dec=subprocess.Popen(["ffmpeg","-v","error","-i",src,"-f","rawvideo","-pix_fmt","yuv420p","-"],stdout=subprocess.PIPE)
enc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","yuv420p10le","-s",f"{W}x{H}","-r","25","-i","-",
  "-c:v","hevc_videotoolbox","-b:v",os.environ.get("BR","60M"),"-profile:v","main10","-tag:v","hvc1","-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709",dst],stdin=subprocess.PIPE)
fs=W*H*3//2; n=0
while True:
    b=dec.stdout.read(fs)
    if len(b)<fs: break
    f=np.frombuffer(b,np.uint8); corr=(1.0/G[min(n,len(G)-1)])[:,None]
    y=f[:W*H].reshape(H,W).astype(np.float32); y=16+(y-16)*corr
    enc.stdin.write(np.clip(np.round(y*4),64,940).astype('<u2').tobytes()); enc.stdin.write((f[W*H:].astype('<u2')*4).tobytes()); n+=1
enc.stdin.close(); enc.wait(); print("frames",n,"->",dst)
