"""python ext.py NAME KEPT : every placed plane of a kept window, one file a colour, lying as on disk (reads the other lane's window once and lets go)"""
import sys, numpy as np, json
sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb3-window/scripts'); sys.dont_write_bytecode=True
from bench import Window
import bench
n,k=sys.argv[1:]; w=Window('G:/strehl-work/tb3-window/store/'+k,turn=0); W=w.wide; K=len(W.frames)
h,wd=W._rect[3],W._rect[2]; print(W._rect,W._size,K,W.numbers[:3],W.numbers[-1])
F=[np.lib.format.open_memmap(f'../m/{n}-{c}.npy','w+',np.float32,(K,h,wd)) for c in 'rgb']; V=[]
for i in range(K):
    r=W._read(i); p=bench._picture(W,r[:-1])
    for c in range(3): F[c][i]=p[...,c]
    V.append([float(np.median(r[-1])),float(p[...,1].mean())])
    if i<2 or i==K//2: print(i,p.min((0,1)),np.median(p,(0,1)),p.max((0,1)),r[-1].min(),r[-1].max())
np.save(f'../m/{n}-whole.npy',W.whole); np.save(f'../m/{n}-v.npy',np.array(V)); json.dump(dict(rect=W._rect,size=W._size,beta=[f['beta'] for f in W.frames]),open(f'../m/{n}.json','w'))
