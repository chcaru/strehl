"""Known answer: planes of the lower wing alone + planes of the upper wing alone, two real pictures at two
real depths through the real lens, added and peeled apart. Truth: the engine's own merge of each alone."""
import sys;sys.path.insert(0,'code')
from peel2 import *; from blurtable import Measured; from view import tone,save; import json,time
d=np.load('out/depths.npz'); K=151; whole=np.load('store/dfly-whole.npy',mmap_mode='r')
a=(2048,96); b=(1024,1888); H,W=int(__import__("os").environ.get("PH","1024")),512; P=64                               # places in the window; margin
zf=lambda z,p:cv2.resize(z.astype(np.float32),(z.shape[1]*32,z.shape[0]*32))[p[0]:p[0]+H,p[1]:p[1]+W]
zl0,zu0=zf(d['zl'],a),zf(d['zu'],b); blur=Measured(); one=np.ones((H,W),np.float32)
A=[np.asarray(np.load('store/dfly-L%d.npy'%l,mmap_mode='r')[:,a[0]>>l:(a[0]+H)>>l,a[1]>>l:(a[1]+W)>>l],np.float32) for l in range(5)]
B=[np.asarray(np.load('store/dfly-L%d.npy'%l,mmap_mode='r')[:,b[0]>>l:(b[0]+H)>>l,b[1]>>l:(b[1]+W)>>l],np.float32) for l in range(5)]
TL=np.array(whole[a[0]:a[0]+H,a[1]:a[1]+W]);TU=np.array(whole[b[0]:b[0]+H,b[1]:b[1]+W])
g=lambda x,s:cv2.GaussianBlur(x,(0,0),s) if s else x
BANDS=((0,1),(1,2),(2,4),(4,8),(8,16),(16,32),(32,64)); m=(slice(P,-P),slice(P,-P))
def score(x,t,o):
    """per band: likeness to its own truth, and how much of the other surface is in it (0 none, 1 all)"""
    r=[]
    for lo,hi in BANDS:
        q=[(g(v,lo)-g(v,hi))[m][...,1].ravel() for v in (x,t,o)]; c=[np.quantile(np.abs(v),.98) for v in q]
        ok=(np.abs(q[1])<c[1])&(np.abs(q[2])<c[2]); u,v,z=[k[ok]-k[ok].mean() for k in q]
        M=np.linalg.lstsq(np.stack([v,z],1),u,rcond=None)[0]; r.append((float(np.corrcoef(u,v)[0,1]),float(M[1])))
    return r
def at(I,z):
    i=np.clip(z,0,I.shape[0]-1.01); n=i.astype(int); f=(i-n)[...,None]; y,x=np.mgrid[:H,:W]; return (1-f)*I[n,y,x]+f*I[n+1,y,x]
def stacker(I):
    """what every stacker answers: at each size of detail, the planes with the most contrast"""
    out=[]
    for l in range(5):
        num=0;den=0
        for k in range(len(I[l])):
            p=I[l][k]; q=cv2.pyrDown(p); band=p-cv2.pyrUp(q,dstsize=(p.shape[1],p.shape[0])) if l<4 else p
            hp=p-g(p,1.5) if l==4 else band; w=(g((hp**2).sum(-1),1.5)+1e-6)**3; w=w[...,None]; num=num+w*band; den=den+w
        out.append(num/den)
    r=out[-1]
    for q in out[-2::-1]: r=q+cv2.pyrUp(r,dstsize=(q.shape[1],q.shape[0]))
    return r
