"""All kept placed planes of a window with its border, half size (mean of the four sites), camera colour, DN over black."""
import sys,time; sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb3-window/scripts')
sys.dont_write_bytecode=True
import numpy as np, cv2
from bench import Window
S='G:/strehl-work/tb3-window/store/'
for n,d in (('stern','e8327911bbe7b38f7a4031a1'),('scar','545d2b8bb83cb411c08b82e2')):
    t=time.time(); w=Window(S+d).wide; h=lambda a:(a[0::2,0::2]+a[1::2,0::2]+a[0::2,1::2]+a[1::2,1::2])/4-w.about['black']
    H,W=w.shape; out=np.lib.format.open_memmap(f'../m/{n}.npy','w+',np.float32,(len(w.planes),H//2,W//2,3))
    b=np.asarray(w.planes[0]); print(n,b.shape,b.min(),np.median(b),b.max(),'corner address',w.where(0,0),flush=True)
    for k in range(len(w.planes)): out[k]=h(np.asarray(w.planes[k]))
    out.flush(); np.save(f'../m/{n}-whole.npy',h(w.whole)); print(n,out.shape,round(time.time()-t))
