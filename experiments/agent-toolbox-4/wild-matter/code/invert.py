"""Colour -> thickness. In the camera's chroma plane the colours of a film wind round white as it thickens. HUE says where on the turn;
the turn itself (the order) is not in the hue. White light laid over a film can only pull its colour towards white, so PURITY rules orders OUT, one-sidedly."""
from film import *
C0=np.array([1/3,1/3,1/3])
E1=np.array([1,-.5,-.5])/np.sqrt(1.5); E2=np.array([0,1,-1])/np.sqrt(2)
def chroma(c):
    c=np.asarray(c,np.float64); s=np.maximum(c.sum(-1),1e-9)[...,None]; p=c/s-C0; return p@E1,p@E2
class Film:
    def __init__(s,cam='7RM4',T=2940,th=0.,lo=120,hi=1400,nn=None):
        s.d=np.arange(lo,hi,1.); u,v=chroma(table(s.d,ssf(cam),T,th,nn=nn)); s.rho=np.hypot(u,v); s.phi=np.unwrap(np.arctan2(v,u))
        if s.phi[-1]<s.phi[0]: s.sgn=-1
        else: s.sgn=1
        s.t=np.maximum.accumulate(s.sgn*s.phi)                       # turn angle, made monotone
        s.u,s.v=u,v
    def orders(s,c,n=4):
        """for each colour: thickness and white share on turn 1..n (nan where the turn does not reach it). share<0: too pure for a film of that order"""
        u,v=chroma(c); a=s.sgn*np.arctan2(v,u); r=np.hypot(u,v); D=[];B=[]
        k0=np.ceil((s.t[0]-a)/(2*np.pi)); 
        for k in range(n):
            t=a+2*np.pi*(k0+k); i=np.interp(t,s.t+np.arange(len(s.t))*1e-9,s.d); q=np.interp(i,s.d,s.rho); D.append(i); B.append(1-r/q)
        return np.stack(D,-1),np.stack(B,-1),r
if __name__=='__main__':
    f=Film(); print('sgn',f.sgn,'backward steps',(np.diff(f.sgn*f.phi)<0).sum(), 'where',f.d[1:][np.diff(f.sgn*f.phi)<0][:20])
    for d in range(120,1400,40): i=d-120; print(d,'turn %.2f'%((f.t[i])/(2*np.pi)),'purity %.3f'%f.rho[i])
    names={'pink core RAW':(5320,1955,1856),'pink 2':(4000,1558,1794),'blue rim':(1238,1283,2446),'violet':(1933,1467,2689),'pale blue':(2871,4569,5463),'cyan sheet':(.17,.75,1),'edge 1':(.42,1,.8),'edge 2':(1,.9,.51),'edge 3':(1,.74,.63),'edge 4':(.7,1,.6)}
    for k,c in names.items():
        o,b,r=f.orders(np.array(c,float)); print(k,'d',o.round(0),'white share',b.round(2),'purity %.3f'%r)
