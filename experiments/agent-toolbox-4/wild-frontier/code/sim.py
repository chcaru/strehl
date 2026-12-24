import numpy as np,cv2,sys
sys.path.insert(0,'G:/strehl-work/tb4-wild-frontier/code')
from holo import *
cv2.setNumThreads(4)
z=np.load('points.npz');P=np.c_[z['X'],z['Y'],z['d']]
SW,SH=200.,270.                                    # the sheet
C=np.load('C4.npy')
def project(xy,E,w,h,f):                           # a pinhole camera at E looking at the middle of the sheet
    fwd=-E/np.linalg.norm(E); right=np.cross(fwd,[0,1,0]); right/=np.linalg.norm(right); up=np.cross(right,fwd)
    v=np.c_[xy,0*xy[:,:1]]-E; Z=v@fwd
    return np.c_[w/2+f*(v@right)/Z,h/2-f*(v@up)/Z]
LAMPR=8.                                           # a small lamp, 16 mm across: a glint is a short dash
tcol=None
def tint(g):
    """colour of a clear film laid on the sheet: it sits at the sheet, so it is read where the glint is"""
    global tcol
    if tcol is None:
        c=cv2.GaussianBlur(C,(0,0),2); m=c.max(2,keepdims=True); tcol=np.where(m>.02,(c/np.maximum(m,.02)),1)
    x=(g[:,0]*1.03/z['mm']+z['cx']).astype('f4'); y=(z['cy']-g[:,1]*1.03/z['mm']).astype('f4')
    return cv2.remap(tcol.astype('f4'),x[None],y[None],cv2.INTER_LINEAR)[0]
def frame(G,E,w,h,ppmm,colour=0.,L=LAMP,ss=2,arcs=0.,gain=1.,B=None):
    f=ppmm*DIST*ss; W,H=w*ss,h*ss
    g,ok,t=glints(G,E,L); d=z['d'][:len(G)]
    ln=np.clip(d*LAMPR/1200*1.2,.10,.5)            # half length of the dash, mm
    a=project(g-t*ln[:,None],E,W,H,f); b=project(g+t*ln[:,None],E,W,H,f)
    im=np.zeros((H,W,3),'f4'); lin=np.zeros((H,W),'f4')
    silver=np.array([.93,.97,1.])
    col=silver[None]*(1-colour)+colour*(tint(g)*.92+.08) if colour else np.repeat(silver[None],len(g),0)
    col=col*(z['b'][:len(g),None] if B is None else B[:,None])
    # exact splat: sum of small gaussians along the dash
    n=5; sig=.075*ppmm*ss
    R=int(np.ceil(sig*3))+1; oy,ox=np.mgrid[-R:R+1,-R:R+1]
    for k in range(n):
        q=(a*(n-1-k)+b*k)/(n-1); qi=np.floor(q).astype(int); fr=q-qi
        for y,x in zip(oy.ravel(),ox.ravel()):
            wt=np.exp(-((x-fr[:,0])**2+(y-fr[:,1])**2)/(2*sig*sig))/n
            X=qi[:,0]+x;Y=qi[:,1]+y;m=ok&(X>=0)&(X<W)&(Y>=0)&(Y<H)&(wt>1e-3)
            for c in range(3): np.add.at(im[...,c],(Y[m],X[m]),(wt*col[:,c])[m])
    if ss>1: im=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
    im*=gain*2.2
    bl=cv2.GaussianBlur(im,(0,0),ppmm*.35)*.35+cv2.GaussianBlur(im,(0,0),ppmm*1.6)*.12
    im=im+bl
    if arcs:
        A=np.zeros((h*2,w*2),'f4'); pts=[ (project(k,E,w*2,h*2,ppmm*DIST*2)*16).astype(np.int32) for k in G[:,::3]]
        for lo in range(0,len(pts),200):
            one=np.zeros((h*2,w*2),'u1'); cv2.polylines(one,pts[lo:lo+200],False,255,1,cv2.LINE_AA,4); A+=one/255.
        A=cv2.resize(A,(w,h),interpolation=cv2.INTER_AREA); im=im+(A*arcs)[...,None]*np.array([.8,.9,1.])
    s=project(np.array([[-SW/2,-SH/2],[SW/2,-SH/2],[SW/2,SH/2],[-SW/2,SH/2]]),E,w,h,ppmm*DIST)
    out=(1-np.exp(-1.5*im))/(1-np.exp(-1.5)); out=np.clip(out,0,1)**(1/2.0)
    o8=(out*255).astype('u1')[...,::-1].copy()
    edge=np.zeros_like(o8); cv2.polylines(edge,[(s*16).astype(np.int32)],True,(74,70,66),1,cv2.LINE_AA,4)
    return np.maximum(o8,edge)
if __name__=='__main__':
    G=grooves(P); np.save('G.npy',G)
    L=np.hypot(*np.moveaxis(np.diff(G,axis=1),2,0)).sum(1); print('grooves',len(G),'metres',L.sum()/1000,'len pct',np.percentile(L,[0,50,100]))
    cv2.imwrite('f0.png',frame(G,eye(0),1080,1400,5.0)); cv2.imwrite('f0c.png',frame(G,eye(np.radians(12)),1080,1400,5.0,1.))
    cv2.imwrite('f0a.png',frame(G,eye(0),1080,1400,5.0,0,arcs=.10))
