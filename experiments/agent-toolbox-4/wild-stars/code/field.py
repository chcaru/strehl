"""python field.py NAME : coma over the whole frame, from the lone points of the finished merge: which way, and how much, the light round a point leans"""
import sys, numpy as np, cv2, tifffile
from scipy.ndimage import maximum_filter
cv2.setNumThreads(4); n=sys.argv[1]; P=dict(scarab='G:/strehl-work/qf-c27/masters/green-scarab/unset/master.tiff',beetle='G:/strehl-work/tb3-window/out/base-beetle/master.tiff')[n]
m=tifffile.memmap(P,mode='r'); H,W=m.shape[:2]; R=10; yy,xx=np.mgrid[-R:R+1,-R:R+1]; rad=np.hypot(yy,xx); ring=(rad>7)&(rad<10); an=(rad<6)&(rad>1.5); out=[]
for y0 in range(0,H,1056):
    U=np.asarray(m[max(y0-20,0):y0+1076]).astype(np.float32).mean(-1); b=cv2.GaussianBlur(U,(0,0),.8); pk=(b==maximum_filter(b,15))&(b>1.5e-3); o=max(y0-20,0)
    for y,x in np.argwhere(pk):
        Y=y+o
        if not(y0<=Y<y0+1056 and R+3<y<U.shape[0]-R-3 and R+3<x<W-R-3): continue
        q=U[y-R:y+R+1,x-R:x+R+1]; bg=np.median(q[ring]); c=q[rad<1.5].mean()-bg
        if c<=1e-4 or q[ring].std()/c>.06 or (q[rad<2.5]-bg).sum()/(q[rad<6]-bg).sum()<.5: continue
        g=b[y-1:y+2,x-1:x+2]; d=lambda a,b_,c_:np.clip((a-c_)/2/(a-2*b_+c_),-.5,.5); oy,ox=d(g[0,1],g[1,1],g[2,1]),d(g[1,0],g[1,1],g[1,2]); p=cv2.warpAffine(U[y-R-1:y+R+2,x-R-1:x+R+2],np.float32([[1,0,ox+1],[0,1,oy+1]]),(2*R+1,2*R+1),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)-bg; t=p[rad<6].sum()
        out.append((Y,x,(p*an*np.sign(yy)).sum()/t,(p*an*np.sign(xx)).sum()/t))
a=np.array(out); np.save(f'../m/{n}-field.npy',a); print(n,len(a),'points'); ny,nx=6,8
for k,nm in ((2,'leans down the rows'),(3,'leans along the columns')):
    print(nm); 
    for i in range(ny):
        r=[]
        for j in range(nx):
            s=a[(a[:,0]//(H/ny)==i)&(a[:,1]//(W/nx)==j)]; r.append(f'{np.median(s[:,k]):+.2f}±{1.25*s[:,k].std()/len(s)**.5:.2f}' if len(s)>25 else '    .     ')
        print('  '.join(r))
Y,X=(a[:,0]-H/2)/1000,(a[:,1]-W/2)/1000; w=np.ones(len(a))
for k in (2,3):
    A=np.c_[Y*0+1,Y,X]; v=a[:,k]; w=np.ones(len(v))
    for _ in range(20): c=np.linalg.lstsq(A*w[:,None],v*w,rcond=None)[0]; e=v-A@c; s=np.median(abs(e))/.6745; w=np.sqrt(1/(1+(e/2/s)**2))
    Cv=np.linalg.inv((A*w[:,None]).T@(A*w[:,None]))*s*s; print('const, per 1000 rows, per 1000 columns',c.round(4),'+-',np.sqrt(np.diag(Cv)).round(4))
