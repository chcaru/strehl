"""Glints that lose or win their light between the two of a pair. A glint: a px of either picture over 5,000 DN that is the greatest within 12 px. Its light: green over 15 x 15 px.
LOST: the cure has under half of it; WON: over twice. Must fail: the cure with every glint's 15 px lit by a third of its light."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(3)
import numpy as np, tifffile, cv2, json
P='G:/strehl-work/qf-pitcard/'
import os; ARMS=(os.environ.get('FIRST_ARM','unset'),os.environ.get('CURE_ARM','cure'))
for s in sys.argv[1:]:
    g=[]
    for a in ARMS:
        v=np.rot90(tifffile.memmap(P+f'whole/{s}-{a}/master.tiff',mode='r')); o=np.empty(v.shape[:2],np.float32)
        for y in range(0,len(v),512): o[y:y+512]=v[y:y+512,:,1]*14848
        g.append(o)
    pool=[]
    for o in g: pool.append((o>5000)&(o>=cv2.dilate(o,np.ones((25,25),'u1'))))
    n=[int(q.sum()) for q in pool]; m=pool[0]|pool[1]
    b=[cv2.boxFilter(np.maximum(o,0),-1,(15,15))[m] for o in g]; at=np.argwhere(m); r=b[1]/b[0]; d=(b[1]-b[0])*225
    keep=[];used=np.zeros(m.shape,bool)
    for i in np.argsort(-np.maximum(b[0],b[1])):
        y,x=at[i]
        if not used[max(y-12,0):y+13,max(x-12,0):x+13].any(): keep.append(i); used[y,x]=True
    k=np.array(keep); R=r[k]
    lost=k[R<.5]; won=k[R>2]
    print(s,'glints: first %d, cure %d, together %d; light LOST (under half) %d, WON (over twice) %d; under 0.8 %d, over 1.25 %d; all glint light, cure over first %.3f; must fail %d'%(*n,len(k),len(lost),len(won),(R<.8).sum(),(R>1.25).sum(),b[1][k].sum()/b[0][k].sum(),(R*.33<.5).sum()))
    f=lambda z:[(int(at[i][1]),int(at[i][0]),round(float(r[i]),2)) for i in sorted(z,key=lambda i:-abs(d[i]))[:14]]
    print('  lost',f(lost)); print('  won',f(won))
