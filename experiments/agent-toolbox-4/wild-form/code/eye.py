"""Facets of an eye measured in a picture. A patch of facets is a net of hexagons, seen aslant: its three waves give
the spacing D and the tilt. The outline of the eye gives the radius R. The angle between facets is D / R: no scale needed."""
import numpy as np,cv2
G0=np.array([[1,0],[.5,3**.5/2]])*2/3**.5
def flat(c,s=5):
    c=c.astype('f4'); bg=cv2.GaussianBlur(c,(0,0),s); sd=np.sqrt(cv2.GaussianBlur((c-bg)**2,(0,0),2*s)); return np.clip((c-bg)/(sd+1e-6),-2.5,2.5)
def patch(z,x,y,n=56,lo=2.6,hi=9.):
    """net of the patch round x, y: D (px), cosine of the tilt, direction of the tilt, how clear (1: nothing)"""
    h=n//2; w=z[y-h:y+h,x-h:x+h]
    if w.shape!=(n,n): return None
    w=(w-w.mean())*np.outer(np.hanning(n),np.hanning(n)); Z=4*n; P=abs(np.fft.fftshift(np.fft.fft2(w,(Z,Z))))**2; f=(np.arange(Z)-Z//2)/Z; fx,fy=np.meshgrid(f,f); r=np.hypot(fx,fy)
    ring=(r>1/hi)&(r<1/lo); 
    # each ring judged against its own noise: grain and slow light make other sizes strong by themselves
    b=(r*Z/4).astype(int); med=np.array([np.median(P[(b==i)]) if (b==i).any() else 1 for i in range(b.max()+1)]); Q=np.where(ring,P/(med[b]+1e-9),0)
    up=(fy>0)|((fy==0)&(fx>0)); q=(Q*up).astype('f4'); pk=(q==cv2.dilate(q,np.ones((9,9),'u1')))&(q>3); I=np.argwhere(pk); I=I[np.argsort(-q[pk])][:9]
    at=lambda g:cv2.remap(Q.astype('f4'),np.array([[g[0]*Z+Z//2]],'f4'),np.array([[g[1]*Z+Z//2]],'f4'),cv2.INTER_LINEAR)[0,0]
    best=None
    for i in range(len(I)):
        for j in range(len(I)):
            if i==j: continue
            g1=np.array([fx[tuple(I[i])],fy[tuple(I[i])]]); g2=np.array([fx[tuple(I[j])],fy[tuple(I[j])]])
            for s in (1,-1):
                g=np.array([g1,s*g2]); d=np.linalg.det(g)
                if d<=0: continue
                v=[at(g[0]),at(g[1]),at(g[0]-g[1])]; r3=np.hypot(*(g[0]-g[1]))
                if not 1/hi<r3<1/lo: continue
                A=np.linalg.inv(g)@G0; u,sv,_=np.linalg.svd(A); 
                if sv[1]/sv[0]<.45: continue
                k=(np.log(np.maximum(v,1e-3))).mean()
                if best is None or k>best[0]: best=(k,sv[0],sv[1]/sv[0],np.degrees(np.arctan2(u[1,1],u[0,1]))%180,min(v))
    return best
def circle(p):
    A=np.c_[2*p,np.ones(len(p))]; c=np.linalg.lstsq(A,(p**2).sum(1),rcond=None)[0]; return c[:2],np.sqrt(c[2]+c[0]**2+c[1]**2)
def scan(img,mask,step=14,n=56):
    z=flat(img); o=[]
    for y in range(n//2,z.shape[0]-n//2,step):
        for x in range(n//2,z.shape[1]-n//2,step):
            if mask[y-n//2:y+n//2,x-n//2:x+n//2].mean()<.97: continue
            b=patch(z,x,y,n)
            if b: o.append((x,y,*b))
    return np.array(o)
