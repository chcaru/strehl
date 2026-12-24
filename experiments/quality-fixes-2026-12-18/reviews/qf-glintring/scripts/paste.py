"""The glints' own planes finished as the picture is: each glint's plane (truth.py) is laid into a copy of the default's master, then developed
with the same recipe. Whatever the finish does to the picture it does to the reference.
    python paste.py <subject>    -> G:/.../paste/<subject>-{plane,next,glow}.tiff and paste/<subject>.npz
plane: the glint's sharpest plane, a disc of 13 px radius, handed over to the picture by 17 px. next: two planes on (the null).
glow: the plane with a false glow, 4 % of the core's light at the core's edge, falling over 3 px (what F3 was written against)."""
import json, sys, shutil, pathlib
import numpy as np, tifffile
from scipy import ndimage as nd
sys.path.insert(0,'.')
G=pathlib.Path('G:/strehl-work/qf-review-glintring'); R=30
YY,XX=np.mgrid[-R:R+1,-R:R+1]; A=np.hypot(YY,XX)
def crops(m,x,y): return np.stack([np.nan_to_num(m[j-R:j+R+1,i-R:i+R+1,:3]) for i,j in zip(x,y)]).astype(np.float32)
def matrix(a,b):
    w=np.ones(len(a),bool)
    for _ in range(5):
        M=np.linalg.lstsq(a[w]/b[w].mean(1,keepdims=True),b[w]/b[w].mean(1,keepdims=True),rcond=None)[0]
        e=np.abs((a@M-b)/b.mean(1,keepdims=True)).max(1); w=e<np.quantile(e,.8)
    M=M*np.median(b[w]/(a[w]@M),0)
    return M,np.percentile((a@M)/b,[25,50,75],0).round(3).tolist()
def grown_core(s):
    d=json.load(open(s['dump']+'.json')); core=np.fromfile(s['dump']+'-core.f32',np.float32).reshape(d['h'],d['w'])
    return np.kron(nd.maximum_filter(core,3)>0,np.ones((2,2),bool))
if __name__=='__main__':
    n=sys.argv[1]; s=json.load(open('subjects.json'))[n]
    z=np.load(G/('truth-%s.npz'%n)); q=np.load(G/('sites-%s.npz'%n)); (G/'paste').mkdir(exist_ok=True)
    x,y,pl=z['x'],z['y'],z['plane']; ok=(pl>0)&(pl<int(z['last'])-2)&(z['after'].any((1,2,3)))
    base=crops(tifffile.memmap(s['default']),x,y)
    sp,sb=z['crop'][:,A>20].mean(1),base[:,A>20].mean(1)
    fit=ok&(sb.min(1)>.002)&(sp.min(1)>5); M,left=matrix(sp[fit],sb[fit]); M=M.astype(np.float32)
    print(n,'sites',len(x),'usable',int(ok.sum()),'fit on',int(fit.sum()),'left',left)
    taken=np.zeros((6336//8,9504//8),bool); use=np.zeros(len(x),bool)
    for i in np.random.default_rng(5).permutation(len(x)):
        if ok[i] and q['drawn'][i]:
            a,b=y[i]//8,x[i]//8
            if not taken[a,b]: use[i]=True; taken[a-4:a+5,b-4:b+5]=True
    W=np.clip((17-A)/4,0,1)[...,None].astype(np.float32)
    g=grown_core(s); i=np.nonzero(use)[0]; CR,AF=z['crop'],z['after']
    files={k:G/'paste'/('%s-%s.tiff'%(n,k)) for k in ('plane','next','glow')}
    for f in files.values(): shutil.copyfile(s['default'],f)
    mm={k:tifffile.memmap(f,mode='r+') for k,f in files.items()}
    for k in i:
        X,Y=x[k],y[k]; sl=np.s_[Y-R:Y+R+1,X-R:X+R+1]
        one,nxt=CR[k]@M,AF[k]@M
        gc=g[sl]; lab,_=nd.label(gc,np.ones((3,3))); c=lab[R-2:R+3,R-2:R+3].max(); own=(lab==c) if c else A<3
        dist=nd.distance_transform_edt(~own); light=max(float((one[...,1]-np.median(one[...,1][(A>14)&(A<19)]))[own].mean()),0)
        glow=one+(np.exp(-dist/3)*.04*light*(dist>0))[...,None].astype(np.float32)*(one[own].mean(0)/max(one[own].mean(0).max(),1e-6))
        for name,c0 in (('plane',one),('next',nxt),('glow',glow)):
            v=np.array(mm[name][sl]); v[...,:3]=v[...,:3]*(1-W)+c0*W; mm[name][sl]=v
    for m in mm.values(): m.flush()
    np.savez(G/'paste'/('%s.npz'%n),i=i,x=x[i],y=y[i],M=M)
    print(n,'pasted',len(i))
