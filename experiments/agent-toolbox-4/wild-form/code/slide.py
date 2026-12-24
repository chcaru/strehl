"""Points between corners may slide along their own edge until the grid bends least (Bookstein 1997, from memory), then go back onto the edge"""
import sys; sys.path.insert(0,'G:/strehl-work/tb4-wild-form/code')
from form import *
def onto(line,q):
    a,b=line[:-1],line[1:]; d=b-a; t=(((q[:,None]-a)*d).sum(-1)/((d**2).sum(-1)+1e-18)).clip(0,1); p=a+t[...,None]*d
    j=np.linalg.norm(p-q[:,None],axis=-1).argmin(1); r=np.arange(len(q)); return p[r,j]
def slide(a,b,ix,curves,rounds=12,stiff=1e-3):
    """a fixed; b's inner points slide on its own curves (a dict of lines in the same units as b)"""
    b=b.copy(); n=len(a); K=kern(a,a)+stiff*np.eye(n); P=np.c_[np.ones(n),a]
    L=np.linalg.inv(np.block([[K,P],[P.T,np.zeros((3,3))]]))[:n,:n]; owner={}
    corners={v[0] for v in ix.values()}|{v[-1] for v in ix.values()}
    for k,v in ix.items():
        for i in v:
            if i not in corners: owner[i]=k
    fr=np.array(sorted(owner))
    for _ in range(rounds):
        T=np.zeros((n,2))
        for k,v in ix.items():
            for j,i in enumerate(v):
                if i in owner: d=b[v[j+1]]-b[v[j-1]]; T[i]=d/np.hypot(*d)
        D=np.zeros((2*n,len(fr))); D[fr,range(len(fr))]=T[fr,0]; D[n+fr,range(len(fr))]=T[fr,1]
        LL=np.kron(np.eye(2),L); A_=D.T@LL@D+1e-9*np.trace(LL)/n*np.eye(len(fr)); s=-np.linalg.solve(A_,D.T@LL@np.r_[b[:,0],b[:,1]])
        s*=min(1,.03/abs(s).max()); b=b+T*0; b[fr]+=T[fr]*s[:,None]
        for k in curves:
            m=[i for i in ix[k] if i in owner]
            if m: b[m]=onto(curves[k],b[m])
    return b
def lines(B,f):
    c={k:f(v) for k,v in B['curves'].items() if k[:-1]!='seam'}; e=(even(B['curves']['seamL'],60)+even(B['curves']['seamR'],60))/2; c['seam']=f(e); return c
