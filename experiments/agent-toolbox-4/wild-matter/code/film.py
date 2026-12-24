"""A film in air seen by this kind of camera: d (nm) -> balanced camera R,G,B. Measured curves of three Sony cameras
(rawtoaces-data, Apache-2.0); a halogen lamp as a black body whose heat is set by the capture's own white balance; chitin's index (butterfly, Leertouwer 2011)."""
import json, numpy as np
P='G:/strehl-work/tb4-wild-matter/dl/'
W=np.arange(400,701,5.)
def ssf(name):
    d=json.load(open(P+name+'.json'))['spectral_data']['data']['main']; k=sorted(d,key=int)
    a=np.array([d[i] for i in k]); return np.stack([np.interp(W,[int(i) for i in k],a[:,j]) for j in range(3)],1)
def bb(T,w=W): return 1/((w*1e-9)**5*(np.exp(1.4388e-2/(w*1e-9*T))-1))
WB=np.array([1.7842,1,2.5732]); WB_D=np.array([2.6584,1,1.4979])    # as shot; the decoder's own for daylight
def lamp(S):
    T=np.arange(2300,6000,20.); e=[]
    for t in T:
        r=(bb(t)[:,None]*S).sum(0); r=r[1]/r; e.append(((np.log(r[[0,2]]/WB[[0,2]]))**2).sum())
    return T[int(np.argmin(e))], min(e)**.5
def n(w=W): return 1.517+8.80e3/w**2
def refl(d,th=0.,pol=None,w=W,nn=None):
    """thickness array -> reflectance (len d, len w); film in air, full Airy sum, mean of the two polarisations"""
    d=np.atleast_1d(np.asarray(d,float))[:,None]; N=n(w) if nn is None else nn; s=np.sin(th)/N; c=np.sqrt(1-s*s); C=np.cos(th)
    out=[]
    for r in ((C-N*c)/(C+N*c),(N*C-c)/(N*C+c)):
        b=np.exp(2j*2*np.pi/w*N*c*d); a=r*(1-b)/(1-r*r*b); out.append(np.abs(a)**2)
    return out[pol] if pol is not None else (out[0]+out[1])/2
def table(d,S,T,th=0.,**k):
    L=bb(T)[:,None]*S; return refl(d,th,**k)@L/L.sum(0)            # a white mirror gives 1,1,1
if __name__=='__main__':
    for c in ('7RM4','7CM2','7M4'):
        S=ssf(c); print(c,'lamp K, misfit',lamp(S),'peaks',W[S.argmax(0)])
    S=ssf('7RM4'); T=lamp(S)[0]; d=np.arange(0,3000,50); t=table(d,S,T)
    for a,b in zip(d,t): print(int(a),(b*100).round(1),'ratio',(b/b.max()).round(2),'sat %.2f'%(1-b.min()/max(b.max(),1e-9)))
