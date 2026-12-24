"""second moment of each lone glint through focus: M(k) = a (k I - K)^2 + C ; K = two focal planes and their directions. python t1.py NAME BLOB_MAX"""
import numpy as np, cv2, sys, json
from scipy.ndimage import maximum_filter
n=sys.argv[1]; A=np.load(f'../m/{n}.npy',mmap_mode='r'); K,h,w,_=A.shape
G=np.stack([np.asarray(A[k][...,1]) for k in range(K)]); g1=np.stack([cv2.GaussianBlur(x,(0,0),1.5) for x in G]); top=g1.max(0); arg=g1.argmax(0)
r=.851 if n=='stern' else float(sys.argv[2]); N=14; R=int(r*N*1.35)+4
pk=(top==maximum_filter(top,17))&(top>np.percentile(top,85)); ys,xs=np.nonzero(pk); o=np.argsort(-top[ys,xs]); yy,xx=np.mgrid[-R:R+1,-R:R+1].astype(np.float32)
rad=np.hypot(xx,yy); out=[]
for i in o:
    x,y,k0=int(xs[i]),int(ys[i]),int(arg[ys[i],xs[i]])
    if not(R<x<w-R and R<y<h-R and N<=k0<K-N): continue
    Ms=[];ks=[];iso=[]
    for k in range(k0-N,k0+N+1):
        q=G[k,y-R:y+R+1,x-R:x+R+1]; rr=r*abs(k-k0)*1.25+5; ring=(rad>rr)&(rad<rr+4); bg=np.median(q[ring]); u=np.where(rad<=rr,q-bg,0); u=np.maximum(u,0); s=u.sum()
        if s<=0: break
        iso.append(np.percentile(q[ring],90)-bg if 0 else (np.percentile(q[ring],95)-bg)/max(u.max(),1e-3)); mx,my=(u*xx).sum()/s,(u*yy).sum()/s; dx,dy=xx-mx,yy-my
        Ms.append([(u*dx*dx).sum()/s,(u*dx*dy).sum()/s,(u*dy*dy).sum()/s,mx,my,s]); ks.append(k-k0)
    if len(ks)<2*N+1: continue
    Ms=np.array(Ms); ks=np.array(ks,float); iso=np.array(iso)
    V=np.c_[ks**2,ks,np.ones_like(ks)]; c=[np.linalg.lstsq(V,Ms[:,j],rcond=None)[0] for j in range(3)]; res=[(Ms[:,j]-V@c[j]).std() for j in range(3)]
    a=(c[0][0]+c[2][0])/2
    if a<=0: continue
    KK=-np.array([[c[0][1],c[1][1]],[c[1][1],c[2][1]]])/(2*a); e,v=np.linalg.eigh(KK)
    out.append(dict(x=x,y=y,k0=k0,a=a,ax=c[0][0],ay=c[2][0],k1=e[0],k2=e[1],ang=float(np.degrees(np.arctan2(v[1,1],v[0,1]))),iso=float(np.median(iso[[0,1,2,-3,-2,-1]])),res=float(np.mean(res)/(a*N*N)),flux=float(Ms[:,5].std()/Ms[:,5].mean()),top=float(top[y,x])))
json.dump(out,open(f'../m/{n}-t.json','w')); a=np.array([[d['a'],d['k1'],d['k2'],d['iso'],d['res'],d['flux']] for d in out]); print(n,len(out)); print(np.percentile(a,[10,25,50,75,90],0).round(3))
ok=[d for d in out if d['iso']<.25 and d['res']<.06 and d['flux']<.2]; print('clean',len(ok)); 
for d in ok[:14]: print({k:(round(v,2) if isinstance(v,float) else v) for k,v in d.items()})
