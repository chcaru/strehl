"""The second way to the same views, for clean pictures: the merge, moved by depth, each pixel's light scaled by what crossed
the aperture at u. The light: read in the out-of-focus planes. A point sharp at plane z sends the light that crossed at u to
x + r u (k - z) in plane k; so the light of pixel x through u is the mean of I_k(x + r u (k - z(x))) over planes 5 to 16 from
focus on both sides, over the same mean taken over the whole aperture."""
import numpy as np, cv2
cv2.setNumThreads(4)
def dense(z,c,sig=(2,4,8,16,32,64)):
    """fill the plane of focus where it is unsure, from the nearest sure places"""
    out,done=z*c**2,c**2+0
    for s in sig:
        a,b=cv2.GaussianBlur(z*c**2,(0,0),s),cv2.GaussianBlur(c**2,(0,0),s); m=np.clip(1-done,0,1); w=m*np.clip(b*4,0,1); out+=w*a/np.maximum(b,1e-9); done+=w
    return (out/np.maximum(done,1e-6)).astype(np.float32)
def rays(A,z,r,us,near=5,far=16,sides=(-1,1),soft=.8):
    """[u,i,j,c]: mean light of each pixel through each u"""
    K,h,w=A.shape[:3]; yy,xx=np.mgrid[:h,:w].astype(np.float32); out=np.zeros((len(us),h,w)+A.shape[3:],np.float32); n=np.zeros((h,w),np.float32)
    P={}
    zi=np.rint(z).astype(int); dz=(z-zi).astype(np.float32); lo,hi=max(0,zi.min()-far),min(K-1,zi.max()+far)
    for k in range(lo,hi+1):
        d=k-z; ok=(np.abs(d)>=near)&(np.abs(d)<=far)&((np.sign(d)==sides[0])|(np.sign(d)==sides[-1]))
        if not ok.any(): continue
        p=np.asarray(A[k]).astype(np.float32); p=cv2.GaussianBlur(p,(0,0),soft); w=(ok*d*d).astype(np.float32); n+=w      # a disc's light falls as 1/d^2: weigh it back
        for i,u in enumerate(us):
            v=cv2.remap(p,xx+r*u[0]*d,yy+r*u[1]*d,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); out[i]+=(v*w[...,None] if v.ndim==3 else v*w)
    return out/np.maximum(n,1)[(None,...)+((None,) if A.ndim==4 else ())],n
def warp(img,z,r,u,k0,near_is=1):
    """forward: pixel x goes to x - r u (z-k0); the nearer (larger z) hides the farther"""
    h,w=z.shape; yy,xx=np.mgrid[:h,:w].astype(np.float32); u=(float(u[0]),float(u[1])); k0=float(k0); z=z.astype(np.float32); D=z.copy()
    for _ in range(10):      # the depth seen at each place of the view; of several answers the nearest wins by taking the largest
        a=[cv2.remap(z,xx+r*u[0]*(q-k0),yy+r*u[1]*(q-k0),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT) for q in (D,)]; D=.5*D+.5*a[0]
    return cv2.remap(img.astype(np.float32),xx+r*u[0]*(D-k0),yy+r*u[1]*(D-k0),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
