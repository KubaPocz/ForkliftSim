import sys, numpy as np, soundfile as sf
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
f,out,t0,t1=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4])
x,sr=sf.read(f); x=x.mean(1) if x.ndim>1 else x; x=x[int(t0*sr):int(t1*sr)]
plt.figure(figsize=(16,5)); plt.specgram(x,NFFT=4096,Fs=sr,noverlap=3072,cmap='magma',vmin=-140); plt.ylim(0,5000)
plt.xticks(np.arange(0,t1-t0,10 if t1-t0>60 else 1), [f"{t0+v:.0f}" for v in np.arange(0,t1-t0,10 if t1-t0>60 else 1)])
plt.tight_layout(); plt.savefig(out,dpi=70)
