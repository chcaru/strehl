"""python find.py NAME : candidate stars: lone bright points, by their best plane, and how alone they stand nine planes either side"""
import sys, numpy as np, cv2, json
from scipy.ndimage import maximum_filter
cv2.setNumThreads(4); n=sys.argv[1]; r=float(sys.argv[2]) if len(sys.argv)>2 else 1.70; N=9
A=np.load(f'../m/{n}-g.npy',mmap_mode='r'); K,h,w=A.shape; top=np.zeros((h,w),np.float32); arg=np.zeros((h,w),np.int32)
for k in range(K):
    g=cv2.GaussianBlur(np.asarray(A[k]),(0,0),.8); m=g>top; top[m]=g[m]; arg[m]=k
np.save(f'../m/{n}-top.npy',top); np.save(f'../m/{n}-arg.npy',arg)
pk=(top==maximum_filter(top,25))&(top>np.percentile(top,80)); ys,xs=np.nonzero(pk); R=int(r*N)+9; yy,xx=np.mgrid[-R:R+1,-R:R+1]; rad=np.hypot(xx,yy); out=[]
for y,x in zip(ys,xs):
    k=arg[y,x]
    if not(R<=x<w-R and R<=y<h-R and N<=k<K-N): continue
    f=np.asarray(A[k,y-R:y+R+1,x-R:x+R+1]); sharp=(f[R,R]-np.median(f[(rad>5)&(rad<8)]))/max(f[rad<1.5].sum(),1)
    q=[np.asarray(A[k+s*N,y-R:y+R+1,x-R:x+R+1]) for s in (-1,1)]; ring=(rad>r*N+3.5)&(rad<r*N+8); inn=rad<r*N*.8
    bg=[np.median(p[ring]) for p in q]; con=[np.mean(p[inn])-b for p,b in zip(q,bg)]; dirt=[p[ring].std()/max(c,1e-3) for p,c in zip(q,con)]
    out.append((x,y,k,top[y,x],sharp,con[0],con[1],dirt[0],dirt[1],bg[0],bg[1]))
a=np.array(out); a=a[(a[:,5]>0)&(a[:,6]>0)]; s=np.maximum(a[:,7],a[:,8]); a=a[np.argsort(s)]; np.save(f'../m/{n}-cand.npy',a); s=np.sort(s)
print(n,len(a),'dirt<.1,.15,.2,.3,.5',[(s<t).sum() for t in (.1,.15,.2,.3,.5)]); print(a[:15].round(2))
t=lambda q,m:(255*np.clip(q/m,0,1)**(1/2.2)).astype(np.uint8); rows=[]
for x,y,k in a[:16,:3].astype(int):
    rr=[]
    for j in (-14,-9,-6,-3,-1,0,1,3,6,9,14):
        q=np.asarray(A[min(max(k+j,0),K-1),y-R:y+R+1,x-R:x+R+1]); rr.append(cv2.resize(t(q,q.max()),(100,100),interpolation=cv2.INTER_CUBIC))
    rows.append(np.concatenate(rr,1))
c=lambda v:np.concatenate(v,0); cv2.imwrite(f'../see/{n}-strips.png',np.concatenate([c(rows[:8]),c(rows[8:])],1))
