import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, json
from base import mm, G
B=json.load(open('C:/strehl-scratch/impl/wt/tb-review-outline/experiments/agent-toolbox-build/outline/bites.json'))
import tifffile
f=mm(G+'finals-2026-12-26/sternocera-b-deep.tiff'); print(f.shape,f.dtype); new=np.load('body-beetle-master.npy',mmap_mode='r'); old=np.load('G:/strehl-work/tb-outline/measured/beetle-master.npy',mmap_mode='r')
L=np.load('lit-beetle-master.npz')['lit']
for b in B['beetle']:
    x,y,w,h=b['box']; c=np.s_[y:y+h,x:x+w]; q=(np.asarray(new[c])==0)&(np.asarray(old[c])==0)
    if not q.any(): print(b['x'],b['y'],'none out'); continue
    v=np.asarray(f[c]).max(-1)[q]/257.; R=np.s_[max(y-60,0):y+h+60,max(x-60,0):x+w+60]; g=np.asarray(new[R])==0; l=L[R].astype(np.float32)[g]; me=L[c].astype(np.float32)[q]
    print(b['x'],b['y'],'out',q.sum(),'finished 0-255 median %.0f most %.0f'%(np.median(v),v.max()),'light there %.0f; everything out within 60 px: median %.0f, tenth to ninetieth %.0f %.0f'%(np.median(me),*np.percentile(l,[50,10,90])))
