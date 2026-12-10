import sys,wave,numpy as np
w=wave.open(sys.argv[1]);sr=w.getframerate();x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,2)[:,0].astype(float)
a,b=float(sys.argv[2]),float(sys.argv[3]);h=int(0.04*sr)
for i in range(int(a*sr),int(b*sr),h):
    s=x[i:i+h]; r=np.sqrt((s**2).mean()); f=np.abs(np.fft.rfft(s)); k=int(1000*h/sr)
    tone=f[k-1:k+2].sum()/(f.sum()+1)>0.3
    print(f"{i/sr:6.2f} {'T' if tone else ' '} {'#'*int(r/60)}")
