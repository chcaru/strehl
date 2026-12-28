import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(4)
"""The middle of each colour's light, as a share of the fold's: on every right render and restoration that is kept, and on those whose colour is off."""
import pathlib, numpy as np
sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb-masters/scripts'); import bench
from card import *
L=sys.modules['bench.lies_on']; O=pathlib.Path(W+'tb-review-masters/out')
def light(m,f):
    near=L._glints(m,f); lit=(f[...,1]>.02)&~near; out=[]
    for c in range(3):
        s=lit&(f[...,c]>.005); out.append((round(float(np.median(m[s][:,c]/f[s][:,c])),5),int(s.sum())))
    return out
if __name__=='__main__':
    for n in WIN:
        w=opened(n); at=L._inside(w)
        for k,f in (('N',N),('C',C),('T',T)):
            m=L.cut(f,w)[at]; g=np.load(O/f'{n}-{k}-with_all.npy')[at]; print(n,k,light(m,g),flush=True)
        g=np.load(O/f'{n}-N-with_all.npy')[at]
        for p in sorted(O.glob(f'{n}-other-*-right.npy')): print(n,p.stem[15:],light(np.load(p)[at],g),flush=True)
