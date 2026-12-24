"""Two smooth surfaces through the peaks of the evidence of focus."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from scipy.signal import find_peaks
def peaks(E,lo=8,hi=143,rel=.12):
    """every clear peak along the planes, per cell: list of (z, height)"""
    K,h,w=E.shape; out=[[[] for _ in range(w)] for _ in range(h)]
    for i in range(h):
        for j in range(w):
            v=E[:,i,j]; v=v-np.quantile(v,.05); v=np.convolve(v,[.25,.5,.25],'same'); m=v[lo:hi].max()
            if m<=0: continue
            q,_=find_peaks(v,height=rel*m,prominence=rel*m*.5)
            for p in q:
                if lo<=p<=hi: out[i][j].append((p+.5*(v[p-1]-v[p+1])/(v[p-1]-2*v[p]+v[p+1]),v[p]/m))
    return out
def _plate(h,w):
    d2=lambda n: sp.diags([1,-2,1],[0,1,2],shape=(n-2,n)); d1=lambda n: sp.diags([-1,1],[0,1],shape=(n-1,n))
    a=sp.kron(sp.eye(h),d2(w)); b=sp.kron(d2(h),sp.eye(w)); c=sp.kron(d1(h),d1(w))*np.sqrt(2); D=sp.vstack([a,b,c]).tocsr(); return D.T@D
def fit(pk,seed,where,reach=9.,stiff=2.,rounds=12):
    """surface through the peaks near it; seed: cells known to show only this surface"""
    h=len(pk);w=len(pk[0]); P=_plate(h,w); z=None
    for r in range(rounds):
        t=np.zeros((h,w));W=np.zeros((h,w))
        for i in range(h):
            for j in range(w):
                if not where[i,j] or (z is None and not seed[i,j]): continue
                c=pk[i][j]
                if not c: continue
                if z is None: q=max(c,key=lambda a:a[1]); t[i,j],W[i,j]=q[0],1
                else:
                    q=min(c,key=lambda a:abs(a[0]-z[i,j])); e=q[0]-z[i,j]
                    if abs(e)<reach: t[i,j]=q[0]; W[i,j]=(.3+.7*q[1])/(1+(e/2.)**2)
        if z is None:
            med=np.median(t[W>0]); W=W/(1+((t-med)/25)**2)
        s=stiff*(30 if r<2 else 5 if r<5 else 1)
        z=sl.spsolve((sp.diags(W.ravel()+1e-9)+s*P).tocsc(),(W*t).ravel()).reshape(h,w)
    return z,W
