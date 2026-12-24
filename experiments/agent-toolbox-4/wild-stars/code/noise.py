"""The noise of one placed plane, drawn: photons and read noise at the photosite, the four shots, the gather's cubic at the plane's own (random) fraction of a pixel."""
import sys, numpy as np, cv2
sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb3-window/scripts'); sys.dont_write_bytecode=True
import bench
GAIN=.366; READ2=(1.6*GAIN)**2                      # DN per electron at ISO 100 (the profile's own number); read noise of some 1.6 e: small here
KEPT=dict(beetle='e8327911bbe7b38f7a4031a1',scarab='545d2b8bb83cb411c08b82e2')
def cr(t): t=abs(t); return np.where(t<1,1.5*t**3-2.5*t**2+1,np.where(t<2,-.5*t**3+2.5*t**2-4*t+2,0.))
def shift(q,fy,fx):
    for ax,f in ((0,fy),(1,fx)):
        k=cr(np.arange(-1,3)-f); q=sum(kk*np.roll(q,-(i-1),ax) for i,kk in enumerate(k))
    return q.astype(np.float32)
def draw(planes,v,sites,rng):
    """planes [12,h,w] DN, v [h,w] the engine's variance (luma): noise [12,h,w]"""
    h,w=v.shape; S=sites; full=np.zeros((3,2*h,2*w),np.float32)
    for p,(dx,dy,c) in zip(planes,S): full[c,dy::2,dx::2]=np.maximum(p,0)
    g=cv2.blur(full[1],(5,5)); extra=np.maximum(v.repeat(2,0).repeat(2,1)/(.201*g+.8),1.)   # where a short exposure stands in, light counts for less
    out=np.empty_like(planes); 
    for c in range(3):
        l=cv2.blur(full[c],(3,3)); var=(READ2+GAIN*l*np.minimum(extra,400))/(2 if c==1 else 1)
        n=rng.standard_normal(l.shape,np.float32)*np.sqrt(var); n=shift(n,*rng.random(2))
        for i,(dx,dy,cc) in enumerate(S):
            if cc==c: out[i]=n[dy::2,dx::2]
    return out
def bands(x):
    out=[]; q=x
    for s in range(4): lo=cv2.GaussianBlur(q,(0,0),1.1); out.append(q-lo); q=lo[::2,::2]
    return out
if __name__=='__main__':
    n=sys.argv[1]; W=bench.Window('G:/strehl-work/tb3-window/store/'+KEPT[n],turn=0).wide; S=W.about['sites']; rng=np.random.default_rng(3)
    for a in map(int,sys.argv[2:]):
        A,B=W._read(a),W._read(a+1); m=(A[:12]+B[:12])/2; d=A[:12]-B[:12]; s=draw(m,A[-1],S,rng)-draw(m,B[-1],S,rng)
        lum=m[[1,2,4,11]].mean(0); lo,hi=np.percentile(lum,[5,60]); print('planes',a,a+1,'level',lo.round(),hi.round())
        for name,i in (('red',0),('green',1),('blue',3)):
            r=[]
            for q,(x,y) in enumerate(zip(bands(d[i]),bands(s[i]))):
                ms=((lum>lo)&(lum<hi))[::2**q,::2**q][:x.shape[0],:x.shape[1]]; f=lambda t:(np.median(abs(t[ms]))/.6745)**2; r.append(f(x)/f(y))
            print(name,'measured variance over drawn, finest to coarsest',np.round(r,2))
