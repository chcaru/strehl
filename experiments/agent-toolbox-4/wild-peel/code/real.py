"""The two real wings where they cross, peeled. python real.py name y0 x0 H W"""
import sys;sys.path.insert(0,'code')
from peel2 import *; from blurtable import Measured; from view import tone,save; import time
name=sys.argv[1]; y0,x0,H,W=map(int,sys.argv[2:6]); d=np.load('out/depths.npz')
full=lambda a,i=cv2.INTER_CUBIC:cv2.resize(a.astype(np.float32),(a.shape[1]*32,a.shape[0]*32),interpolation=i)[y0:y0+H,x0:x0+W]
zu,zl=full(d['zu']),full(d['zl']); zl=np.minimum(zl,zu-6)
def poly(p):
    m=np.zeros((H,W),np.float32); cv2.fillPoly(m,[(np.array(p)*4-[x0,y0]).round().astype(np.int32)],1.); return m
mu=poly([(287,0),(289,228),(299,304),(318,465),(327,528),(329.5,543),(342,583),(350.7,620.5),(362,670.5),(377,713),(387,748),(402,785.5),(414.5,818),(426,854),(430.5,857.5),(458,843.5),(480.5,841),(503,828),(562,815),(700,700),(700,0)]); ml=poly([(0,0),(462,0),(462,1100),(0,1100)])
mu=cv2.GaussianBlur(cv2.dilate(mu,np.ones((9,9))),(0,0),4); ml=cv2.GaussianBlur(ml,(0,0),4)
S=[np.asarray(np.load('store/dfly-L%d.npy'%l,mmap_mode='r')[:,y0>>l:(y0+H)>>l,x0>>l:(x0+W)>>l],np.float32) if l else np.load('store/dfly-L0.npy',mmap_mode='r')[:,y0:y0+H,x0:x0+W] for l in range(5)]
U,L,tu,tl,rs=peel(S,np.arange(151),zu,zl,mu,ml,Measured())
M=np.load('store/dfly-whole.npy',mmap_mode='r')[y0:y0+H,x0:x0+W]; big=lambda a:cv2.resize(a,(W//4,H//4))
np.savez('out/real-%s.npz'%name,U=U,L=L,M=M,zu=zu[::4,::4],zl=zl[::4,::4],mu=mu,ml=ml,tu=np.stack([big(a) for a in tu]),tl=np.stack([big(a) for a in tl]),rs=np.stack([big(a) for a in rs]),at=(y0,x0))
wb=np.array([2.1,1,1.6]); save('tmp/real-%s.png'%name,np.hstack([tone(x*wb) for x in (M,U,L)]))
