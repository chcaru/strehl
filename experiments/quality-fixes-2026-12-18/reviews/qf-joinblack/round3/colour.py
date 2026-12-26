"""The matrix from a kept plane's light to the master's, from single shots of the author's list against the same planes in the strips: M (3 x 3)."""
from lib3 import *
def matrix(npz='strip1.npz',n='dragonfly'):
    d=np.load(R/npz); P,C,_=glints(n); a,b=[],[]
    for j,(x,y) in enumerate(d['L']):
        for k in range(len(P)):
            px,py,pl=map(int,P[k]); X,Y=px-48,py-47
            if np.hypot(px-x,py-y)<60 and pl in d['plane']:
                q=d['cube'][list(d['plane']).index(pl),j]; x0,y0=x-40,y-40                       # full-size corner of the strip, even against the window
                ax,ay=max(X,x0),max(Y,y0); ax+=(ax-x0)%2; ay+=(ay-y0)%2; ex,ey=min(X+96,x0+80),min(Y+96,y0+80); w_,h_=(ex-ax)//2*2,(ey-ay)//2*2
                if w_<20 or h_<20: continue
                s=C[k][ay-Y:ay-Y+h_,ax-X:ax-X+w_].reshape(h_//2,2,w_//2,2,3).mean((1,3)); a.append(q[(ay-y0)//2:(ay-y0+h_)//2,(ax-x0)//2:(ax-x0+w_)//2].reshape(-1,3)); b.append(s.reshape(-1,3))
    a=np.concatenate(a).astype('f8'); b=np.concatenate(b).astype('f8'); w=1/(a.sum(1)+300)
    for _ in range(8):
        M=np.linalg.lstsq(a*w[:,None],b*w[:,None],rcond=None)[0]; e=np.abs(b-a@M).sum(1)/(a.sum(1)+300); w=1/(a.sum(1)+300)/(1+(e/np.median(e))**2)
    return M,np.median(np.abs(b-a@M).sum(1)/np.abs(b).sum(1)),len(a)
if __name__=='__main__': M,e,k=matrix(); print(M*1e5,'typical error',e,k)
