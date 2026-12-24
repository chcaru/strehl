"""how a glint's middle walks through focus: it says which side of the lens its light went through, so which way its facet faces. Near planes against far planes; another glint; and what all share."""
import json, numpy as np
A=np.load('../m/stern.npy',mmap_mode='r'); D=json.load(open('../m/stern-s.json')); G={}; r=.851; N=14; R=int(r*N*1.35)+4; yy,xx=np.mgrid[-R:R+1,-R:R+1].astype(np.float32); rad=np.hypot(xx,yy)
def mid(d,k):
    q=np.asarray(A[d['k0']+k][d['y']-R:d['y']+R+1,d['x']-R:d['x']+R+1,1]); rr=r*abs(k)*1.25+5; bg=np.median(q[(rad>rr)&(rad<rr+4)]); u=np.maximum(np.where(rad<=rr,q-bg,0),0); return np.array([(u*xx).sum(),(u*yy).sum()])/u.sum()
def walk(d,ks): v=np.array([(mid(d,k)-mid(d,-k))/2 for k in ks]); k=np.array(ks,float); return (v*k[:,None]).sum(0)/(k*k).sum()/r
a=np.array([walk(d,range(3,8)) for d in D]); b=np.array([walk(d,range(8,15)) for d in D]); p=np.random.default_rng(1).permutation(len(a)); c=lambda a,b:[float(np.corrcoef(a[:,i],b[:,i])[0,1].round(3)) for i in (0,1)]
print('near against far planes r',c(a,b),'another glint',c(a,b[p]),'shared walk, in lens radii',b.mean(0).round(3),'spread',b.std(0).round(3))
