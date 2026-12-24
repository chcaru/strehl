"""Known answer. A made film of known thickness, 'photographed' by ANOTHER camera of the same maker under ANOTHER lamp heat, tilted, with scattered light over it,
the sensor's noise, 14-bit steps, and then read by the same reader as the wing. Also things that are NOT a film: must be refused."""
from invert import *; import cv2, sys
rng=np.random.default_rng(3); O='G:/strehl-work/tb4-wild-matter/'
FL=np.array([.78,.87,1.])                                        # what flakes on the wing look like (MEASURED, flakes.py)
def scape(lo,hi,h=480,w=960):
    """five cells, thicker towards their veins, on a slope"""
    y,x=np.mgrid[:h,:w]; c=(x%192)/192-.5; r=np.maximum(abs(c)*2,abs(y/h-.5)*2); z=.55*np.clip(r,0,1)**3+.45*x/w; return lo+(hi-lo)*z/z.max()
def photo(d,cam='7CM2',T=3050,th=np.radians(25),share=.25,peak=6000.,nn=None):
    k=np.arange(max(d.min()-2,0),d.max()+3,1.); t=table(k,ssf(cam),T,th,nn=nn); c=np.stack([np.interp(d,k,t[:,i]) for i in range(3)],-1); c/=c.max()
    h,w=d.shape; y,x=np.mgrid[:h,:w]; lit=np.exp(-((y/h-.5)/.35)**2); veil=share/(1-share)*np.median(c[lit>.5].max(-1))
    c=(c+veil*FL)*lit[...,None]*peak; raw=c/WB; raw=np.maximum(raw,0); e=rng.normal(size=raw.shape)*np.sqrt(raw/2.6+9)/2       # four shots a plane
    c=np.round(raw+e)*WB; return cv2.blur(c.astype(np.float32),(4,4)),lit>.25
def read(c,f,n=3): return f.orders(c,n)
def excluded(c,f,tol,n=3,least=.02):
    """a turn is out when more than 2 % of the pixels are too pure for it by more than tol"""
    d,b,r=f.orders(c.reshape(-1,3),n); ok=r>.03; return [(b[ok,k]<-tol).mean() for k in range(n)]
if __name__=='__main__':
    f=Film()
    print('camera and lamp alone: how pure may a film look at most? worst error over cameras, lamp heat, tilt')
    w=[];dd=[]
    for cam in ('7RM4','7CM2','7M4'):
        for T in (2700,2940,3200):
            for th in (0,30,45):
                k=np.arange(150,440,5.); c=table(k,ssf(cam),T,np.radians(th))/(table(np.array([5000.]),ssf(cam),T)*0+1); d,b,r=f.orders(c,3); t=0 if False else None
                for i,x in enumerate(k):
                    j=int(np.nanargmin(abs(d[i]-x))); w.append(b[i,j]); dd.append((d[i,j]-x)/x)
    print(' white share where the truth is 0: 1..99 %',np.percentile(w,[1,5,50,95,99]).round(3)); print(' thickness error, share of the thickness',np.percentile(dd,[1,5,50,95,99]).round(3))
    for (lo,hi) in ((155,250),(320,430),(480,600)):
        d=scape(lo,hi)
        for s in (0,.25,.5):
            c,m=photo(d,share=s); D,B,r=read(c,f); k=int(np.argmin([abs(np.nanmedian((D[...,j]-d)[m])) for j in range(3)])); e=(D[...,k]-d)[m&(r>.05)]
            print(f'film {lo}..{hi} nm, white share {s}: right turn is {k+1}; error median {np.median(e):+.0f}, 90 % within {np.percentile(abs(e),90):.0f} nm; too pure for turn 1,2,3:',np.round(excluded(c[m],f,.15),3))
    d=np.full((480,960),2300.)+scape(0,300); c,m=photo(d,share=0); r=read(c,f)[2]; print('membrane of 2300..2600 nm: purity median %.3f max %.3f'%(np.median(r[m]),np.percentile(r[m],99)))
