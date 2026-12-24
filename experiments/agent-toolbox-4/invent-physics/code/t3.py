"""is the pair of focal planes real? the same glints from the odd and from the even planes; a control with the partner taken from another glint; and what the lens itself adds (the rounder half)."""
import json, numpy as np
d=np.load('../m/Hd.npy')[0]; print('plane number: back',d[300,190:210].mean().round(1),'front foot (296 px cell)',d[52:56,16:22].mean().round(1),'hind foot',d[470:480,60:66].mean().round(1))
n='stern'; A=np.load(f'../m/{n}.npy',mmap_mode='r'); K,h,w,_=A.shape; D=[d for d in json.load(open(f'../m/{n}-t.json')) if d['iso']<.25 and d['res']<.06 and d['flux']<.2]
G=np.stack([np.asarray(A[k][...,1]) for k in range(K)]); r=.851; N=14; R=int(r*N*1.35)+4; yy,xx=np.mgrid[-R:R+1,-R:R+1].astype(np.float32); rad=np.hypot(xx,yy)
def fit(x,y,k0,ks):
    M=[]
    for k in ks:
        q=G[k0+k,y-R:y+R+1,x-R:x+R+1]; rr=r*abs(k)*1.25+5; bg=np.median(q[(rad>rr)&(rad<rr+4)]); u=np.maximum(np.where(rad<=rr,q-bg,0),0); s=u.sum(); dx,dy=xx-(u*xx).sum()/s,yy-(u*yy).sum()/s; M.append([(u*dx*dx).sum()/s,(u*dx*dy).sum()/s,(u*dy*dy).sum()/s])
    ks=np.array(ks,float); V=np.c_[ks**2,ks,ks*0+1]; c=np.linalg.lstsq(V,np.array(M),rcond=None)[0]; a=(c[0,0]+c[0,2])/2; return -c[1]/(2*a)      # xx, xy, yy of K
E=np.array([fit(d['x'],d['y'],d['k0'],range(-N,N+1,2)) for d in D]); O=np.array([fit(d['x'],d['y'],d['k0'],range(-N+1,N,2)) for d in D])
s=lambda K:np.c_[K[:,0]-K[:,2],2*K[:,1]]            # the two numbers of the bend: along x less along y, and the diagonal
e,o=s(E),s(O); print('odd against even planes, r',[np.corrcoef(e[:,i],o[:,i])[0,1].round(3) for i in (0,1)],'rms diff planes',np.sqrt(((e-o)**2).mean(0)).round(2)); p=np.random.default_rng(1).permutation(len(e)); print('partner from another glint, r',[np.corrcoef(e[:,i],o[p][:,i])[0,1].round(3) for i in (0,1)])
print('mean of all (what lens + lamp would add alike)',((e+o)/2).mean(0).round(2),'spread',((e+o)/2).std(0).round(2)); g=np.hypot(*((e+o)/2).T); print('gap between the two focal planes: 10, 50, 90 pct',np.percentile(g,[10,50,90]).round(2)); 
# near-only against far-only halves: the law, not a fit of one side
E=np.array([fit(d['x'],d['y'],d['k0'],list(range(-N,1))) for d in D]); O=np.array([fit(d['x'],d['y'],d['k0'],list(range(0,N+1))) for d in D]); e,o=s(E),s(O); print('front half against back half of the planes, r',[np.corrcoef(e[:,i],o[:,i])[0,1].round(3) for i in (0,1)])
print('--- with one spreading rate for both directions')
def fit2(x,y,k0,ks):
    M=[]
    for k in ks:
        q=G[k0+k,y-R:y+R+1,x-R:x+R+1]; rr=r*abs(k)*1.25+5; bg=np.median(q[(rad>rr)&(rad<rr+4)]); u=np.maximum(np.where(rad<=rr,q-bg,0),0); s=u.sum(); dx,dy=xx-(u*xx).sum()/s,yy-(u*yy).sum()/s; M.append([(u*dx*dx).sum()/s,(u*dx*dy).sum()/s,(u*dy*dy).sum()/s])
    M=np.array(M); ks=np.array(ks,float); A0=.24; V=np.c_[ks,ks*0+1]
    f=lambda v:np.linalg.lstsq(V,v,rcond=None)[0][0]
    return np.array([-f(M[:,0]-M[:,2])/(2*A0),-f(2*M[:,1])/(2*A0)])
E=np.array([fit2(d['x'],d['y'],d['k0'],list(range(-N,1))) for d in D]); O=np.array([fit2(d['x'],d['y'],d['k0'],list(range(0,N+1))) for d in D]); print('front half against back half, r',[np.corrcoef(E[:,i],O[:,i])[0,1].round(3) for i in (0,1)],'rms diff',np.sqrt(((E-O)**2).mean(0)).round(2))
o=O[np.random.default_rng(1).permutation(len(O))]; print('another glint',[np.corrcoef(E[:,i],o[:,i])[0,1].round(3) for i in (0,1)])
print('--- the part that turns over at focus (odd in k), from the near planes and from the far planes')
def mom(x,y,k0,k):
    q=G[k0+k,y-R:y+R+1,x-R:x+R+1]; rr=r*abs(k)*1.25+5; bg=np.median(q[(rad>rr)&(rad<rr+4)]); u=np.maximum(np.where(rad<=rr,q-bg,0),0); s=u.sum(); dx,dy=xx-(u*xx).sum()/s,yy-(u*yy).sum()/s; return np.array([(u*(dx*dx-dy*dy)).sum()/s,2*(u*dx*dy).sum()/s])
def odd(d,ks): 
    v=np.array([(mom(d['x'],d['y'],d['k0'],k)-mom(d['x'],d['y'],d['k0'],-k))/2 for k in ks]); k=np.array(ks,float); return -(v*k[:,None]).sum(0)/(k*k).sum()/(2*.24)
def even(d,ks): return np.mean([(mom(d['x'],d['y'],d['k0'],k)+mom(d['x'],d['y'],d['k0'],-k))/2/(k*k*.24) for k in ks],0)
E=np.array([odd(d,range(3,8)) for d in D]); O=np.array([odd(d,range(8,15)) for d in D]); print('r',[np.corrcoef(E[:,i],O[:,i])[0,1].round(3) for i in (0,1)],'rms diff planes',np.sqrt(((E-O)**2).mean(0)).round(2),'slope',[np.polyfit(E[:,i],O[:,i],1)[0].round(2) for i in (0,1)])
o=O[np.random.default_rng(1).permutation(len(O))]; print('another glint',[np.corrcoef(E[:,i],o[:,i])[0,1].round(3) for i in (0,1)]); ev=np.array([even(d,range(8,15)) for d in D]); print('part that does not turn over (a pupil only partly filled), share of the disc',np.percentile(np.hypot(*ev.T),[10,50,90]).round(2))
json.dump([dict(d,s=(( E[i]+O[i])/2).tolist()) for i,d in enumerate(D)],open('../m/stern-s.json','w'))
