"""Grooves for a sheet that shows a focus-stacked animal at its captured depth, by its glints alone.
Units mm. The sheet is z=0, x right, y up, the eye at z>0. Points lie behind the sheet at z=-d."""
import numpy as np
DIST=600.;LAMP=np.array([0,849.,849.]);RANGE=18.   # the eye, the lamp (45 degrees up, 1.2 m), half the swing
PHI=np.radians(np.arange(-RANGE,RANGE+.01,.5))
def eye(p,dist=DIST): return np.array([dist*np.sin(p),0,dist*np.cos(p)])
def half(x,y,E,L):
    """in-plane part of (direction to the lamp + direction to the eye), at sheet points x,y"""
    def u(Q):
        dx,dy=Q[0]-x,Q[1]-y; n=np.sqrt(dx*dx+dy*dy+Q[2]**2); return dx/n,dy/n
    a,b=u(E),u(L); return a[0]+b[0],a[1]+b[1]
def grooves(P,L=LAMP):
    """P: n x 3 (X, Y, d). One polyline a point: x is exact at every eye angle, y follows from the law of a groove:
    it shines where it runs square to the half direction."""
    X,Y,d=P.T; n=len(P); G=np.zeros((n,len(PHI),2)); m=len(PHI)//2
    xs=[];ys0=None
    for p in PHI:
        E=eye(p); s=d/(d+E[2]); xs.append(X+(E[0]-X)*s)
    xs=np.array(xs).T; E=eye(0); y0=Y+(0-Y)*d/(d+E[2])
    G[:,:,0]=xs; G[:,m,1]=y0
    for step in (1,-1):
        y=y0.copy(); k=m
        while 0<=k+step<len(PHI):
            x=xs[:,k]; dx=xs[:,k+step]-x
            hx,hy=half(x,y,eye(PHI[k]),L); s1=-hx/hy
            hx,hy=half(x+dx,y+s1*dx,eye(PHI[k+step]),L); s2=-hx/hy
            y=y+dx*(s1+s2)/2; k+=step; G[:,k,1]=y
    return G
def glints(G,E,L=LAMP):
    """Where does each groove shine for an eye at E? Knows only the polylines. Independent of how they were made."""
    A,B=G[:,:-1],G[:,1:]; t=B-A; mid=(A+B)/2
    hx,hy=half(mid[...,0],mid[...,1],E,L); f=(t[...,0]*hx+t[...,1]*hy)/np.hypot(t[...,0],t[...,1])
    s=np.sign(f); c=s[:,:-1]*s[:,1:]<=0; i=c.argmax(1); ok=c.any(1); r=np.arange(len(G))
    f0,f1=f[r,i],f[r,i+1]; w=f0/np.where(f0==f1,1,f0-f1)
    g=mid[r,i]*(1-w)[:,None]+mid[r,i+1]*w[:,None]
    tt=t[r,i]; return g,ok,tt/np.linalg.norm(tt,axis=1,keepdims=True)
def triangulate(gl,gr,El,Er):
    """the point in space that two eyes see where each sees its own glint: middle of the shortest line between the two rays"""
    a=np.c_[gl,0*gl[:,:1]]-El; b=np.c_[gr,0*gr[:,:1]]-Er
    a/=np.linalg.norm(a,axis=1,keepdims=True); b/=np.linalg.norm(b,axis=1,keepdims=True)
    w=El-Er; ab=(a*b).sum(1); aw=(a*w).sum(1); bw=(b*w).sum(1); D=1-ab**2
    s=(ab*bw-aw)/D; t=(bw-ab*aw)/D
    p=El+a*s[:,None]; q=Er+b*t[:,None]; return (p+q)/2,np.linalg.norm(p-q,axis=1)
