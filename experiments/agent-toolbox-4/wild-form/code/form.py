"""The mathematics: thin-plate splines (Bookstein 1989, from memory), their flow, evening left and right, and the simplest formula."""
import sys; sys.path.insert(0,'G:/strehl-work/tb4-wild-form/code')
from marks import *
def U(r2): return .5*r2*np.log(r2+1e-20)
def kern(X,Q): return U(((X[:,None]-Q[None])**2).sum(-1))
class Spline:
    """bends the plane so that points q land on p. lam: how stiff (0: exactly through the points). Works in units of the body"""
    def __init__(s,q,p,lam=0.):
        s.q=q; n=len(q); K=kern(q,q)+lam*np.eye(n); P=np.c_[np.ones(n),q]
        M=np.block([[K,P],[P.T,np.zeros((3,3))]]); s.c=np.linalg.solve(M,np.r_[p,np.zeros((3,2))]); s.n=n
    def __call__(s,X,part=200000//114):
        o=np.empty((len(X),2))
        for i in range(0,len(X),20000):
            x=X[i:i+20000]; o[i:i+20000]=kern(x,s.q)@s.c[:s.n]+np.c_[np.ones(len(x)),x]@s.c[s.n:]
        return o
    def bend(s): K=kern(s.q,s.q); w=s.c[:s.n]; return np.trace(w.T@K@w)
def frame(P,ix,B):
    """turn so that the middle line stands upright, length (front of the shield to the tips) is 1, origin at the shield's front"""
    a=P[ix['collarL'][0]]; b=(P[ix['wingL'][-1]]+P[ix['wingR'][-1]])/2; d=b-a; L=np.hypot(*d); e=d/L
    R=np.array([[e[1],-e[0]],[e[0],e[1]]])          # rows: to the right, and to the tail
    return (lambda X:(np.asarray(X,float)-a)@R.T/L),(lambda Y:np.asarray(Y,float)*L@R+a),L
def procrustes(X,Y):
    """Y laid on X with turn, size and shift only (least squares). Gives Y moved, and the root mean square distance"""
    x,y=X-X.mean(0),Y-Y.mean(0); u,s,v=np.linalg.svd(y.T@x); R=u@v; k=s.sum()/(y**2).sum(); Z=k*y@R+X.mean(0); return Z,np.sqrt(((Z-X)**2).sum(1).mean()),k
def rms(d): return np.sqrt((d**2).sum(1).mean())
def even_sides(P,t):
    M=P[t]*[-1,1]; M,_,_=procrustes(P,M); return (P+M)/2, rms(P-M)/2
def jac(f,X,h=1e-3):
    dx=(f(X+[h,0])-f(X-[h,0]))/(2*h); dy=(f(X+[0,h])-f(X-[0,h]))/(2*h); return np.stack([dx,dy],-1)
if __name__=='__main__':
    PA,ix=trunk(CY); PB,_=trunk(SC); t=twins(ix)
    fa,ga,La=frame(PA,ix,CY); fb,gb,Lb=frame(PB,ix,SC); a,b=fa(PA),fb(PB)
    print('length px',La,Lb,'n',len(a))
    ea,da=even_sides(a,t); eb,db=even_sides(b,t); print('left against right, rms from the even form, in hundredths of the length: jewel %.2f, scarab %.2f'%(100*da,100*db))
    _,d0,k=procrustes(b,a); print('between the two, size and turn taken out: %.2f %% of length'%(100*d0))
    def fit(basis,X,Y):
        c,_,_,_=np.linalg.lstsq(basis(X),Y,rcond=None); return rms(basis(X)@c-Y),c
    for name,bs in dict(affine=lambda X:np.c_[np.ones(len(X)),X]).items(): print(name,'left %.2f %%'%(100*fit(bs,a,b)[0]), 'even %.2f'%(100*fit(bs,ea,eb)[0]))
    # one rule for an even animal: x' = x * W(y), y' = H(y) + x^2 * C(y)
    for nw,nh,nc in ((1,2,0),(2,2,0),(3,2,0),(3,3,0),(4,3,0),(4,4,0),(4,4,1),(4,4,2),(5,5,3)):
        x,y=ea.T; Bw=np.stack([x*y**i for i in range(nw)],1); Bh=np.stack([y**i for i in range(nh)]+[x*x*y**i for i in range(nc)],1)
        cw=np.linalg.lstsq(Bw,eb[:,0],rcond=None)[0]; ch=np.linalg.lstsq(Bh,eb[:,1],rcond=None)[0]
        r=rms(np.c_[Bw@cw,Bh@ch]-eb); print(nw,nh,nc,nw+nh+nc,'numbers: left over %.2f %%'%(100*r),cw.round(2),ch.round(2))
    for lam in (0,1e-5,1e-4,1e-3):
        f=Spline(a,b,lam); X=np.stack(np.meshgrid(np.linspace(-.5,.5,81),np.linspace(-.2,1.1,105)),-1).reshape(-1,2)
        import cv2; poly=np.vstack([a[ix['headL'][::-1]],a[ix['headR'][1:]],a[ix['eyeR'][1:]],a[ix['shieldR']],a[ix['wingR']],a[ix['wingL'][::-1]],a[ix['shieldL'][::-1]],a[ix['eyeL'][::-1]]]).astype('f4')
        inside=np.array([cv2.pointPolygonTest(poly[:,None],tuple(map(float,q)),False)>=0 for q in X])
        J=np.linalg.det(jac(f,X)); print('lam',lam,'miss %.2f %%'%(100*rms(f(a)-b)),'bend %.3f'%f.bend(),'det inside',J[inside].min().round(3),J[inside].max().round(2),'outside',J[~inside].min().round(3), 'folded inside',(J[inside]<=0).sum(),'outside',(J[~inside]<=0).sum())
    f=Spline(a,b,0); h=f(fa(CY['held'])); print('shield corners said',h.round(3),'are',fb(SC['held']).round(3))
