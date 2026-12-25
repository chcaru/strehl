"""show.py <arms,comma> <x,y,half> ... : sharp plane?, baseline, arms, side by side, enlarged by doubling."""
import sys, numpy as np, replay as r, cv2
from bench.detail import picture
w=r.window(); arms=['my-rule']+sys.argv[1].split(','); a=[np.load(r.G/f'out/{n}.npy',mmap_mode='r') for n in arms]
for q in sys.argv[2:]:
    n,x,y,h,k=q.split(','); x,y,h=int(x)-3072,int(y)-2560,int(h); s=np.s_[y-h:y+h,x-h:x+h]; p=[w.planes[int(k)][s]]+[v[s] for v in a]
    top=float(np.clip(6*np.median(p[1][...,1]),150,4000)); z=max(1,512//(2*h)); i=picture(np.concatenate([v*np.array([2,1,1.6]) for v in p],1),0,top).repeat(z,0).repeat(z,1); cv2.imwrite(str(r.G/f'out/show-{n}.png'),i[...,::-1])
