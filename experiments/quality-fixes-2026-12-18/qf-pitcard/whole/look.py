"""v.py subject half mag out x,y ... : developed pair, unset | cure, with names"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, tifffile, cv2
P='G:/strehl-work/qf-pitcard/sheets/'
s,h,m,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; pts=[tuple(map(int,p.split(','))) for p in sys.argv[5:]]
A=[tifffile.memmap(P+f'{s}-{a}.tiff',mode='r') for a in ('unset','cure')]
if A[0].shape[0]<A[0].shape[1]: A=[np.rot90(a) for a in A]
rows=[]
for x,y in pts:
    c=[]
    for a in A:
        y0,x0=max(0,min(y-h,a.shape[0]-2*h)),max(0,min(x-h,a.shape[1]-2*h)); v=(np.asarray(a[y0:y0+2*h,x0:x0+2*h])>>8).astype('u1')
        if '-b' in out: v=(255*np.clip(v/255*2.5,0,1)**.8).astype('u1')
        v=v.repeat(m,0).repeat(m,1); c.append(np.pad(v,((0,4),(0,4),(0,0)),constant_values=128))
    r=np.concatenate(c,1).copy(); cv2.putText(r,f'{x},{y}',(6,18),0,.55,(255,255,0),1); rows.append(r)
n=int(np.ceil(len(rows)/3)); cols=[np.concatenate(rows[i*n:(i+1)*n]) for i in range(3) if rows[i*n:(i+1)*n]]
H=max(c.shape[0] for c in cols); cols=[np.pad(c,((0,H-c.shape[0]),(0,8),(0,0))) for c in cols]
cv2.imwrite(P+out+'.png',np.concatenate(cols,1)[...,::-1])
