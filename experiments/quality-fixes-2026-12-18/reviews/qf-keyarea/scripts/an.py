import numpy as np,tifffile,cv2,json,sys,hashlib,pathlib
O=pathlib.Path('G:/strehl-work/qf-review-keyarea/out'); R='C:/strehl-scratch/impl/qf-review-keyarea/rec/'
H,W=6336,9504
rd=lambda n: tifffile.imread(O/(n+'.tif'))
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()[:16]
def poly(rec,which=None):
    r=json.load(open(R+rec+'.strehl-edits.json'))['regions']; out=[]
    for q in r:
        if which and q['name']!=which: continue
        out.append(np.array(q['shape']['points'],np.float64)*[W,H])
    return out
def inside(P):
    """pixel centres inside, even-odd, exact on the float outline"""
    m=np.zeros((H,W),bool)
    for p in P:
        for y in range(max(0,int(p[:,1].min())-1),min(H,int(p[:,1].max())+2)):
            yc=y+.5; a=p; b=np.roll(p,-1,0); c=(a[:,1]>yc)!=(b[:,1]>yc)
            if not c.any(): continue
            xs=np.sort(a[c,0]+(b[c,0]-a[c,0])*(yc-a[c,1])/(b[c,1]-a[c,1]))
            for i in range(0,len(xs)-1,2):
                x0=int(np.ceil(xs[i]-.5)); x1=int(np.floor(xs[i+1]-.5))+1; m[y,max(x0,0):min(x1,W)]=True
    return m
def depth(m):
    e=cv2.copyMakeBorder(m.astype(np.uint8),1,1,1,1,cv2.BORDER_REPLICATE); return cv2.distanceTransform(e,cv2.DIST_L2,5)[1:-1,1:-1]

import psutil,atexit
atexit.register(lambda: print('peak private-ish GB %.1f'%(psutil.Process().memory_info().peak_pagefile/2**30)))
