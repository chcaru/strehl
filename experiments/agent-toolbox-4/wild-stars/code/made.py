"""python made.py : made points through a KNOWN lens, laid into the real planes of the beetle, then found and measured as the real ones are.
The maker shares no code with the measurer: a finer grid, a hard iris, five wavelengths, round sources, the gather done as a real resampling at each plane's own fraction of a pixel, photon noise."""
import numpy as np, sys, cv2
PI=np.pi; seed=int(sys.argv[1]); rng=np.random.default_rng(seed); tag=sys.argv[2]
n='beetle'; A=np.load(f'../m/{n}-g.npy',mmap_mode='r'); top=np.load(f'../m/{n}-top.npy'); arg=np.load(f'../m/{n}-arg.npy'); K,h,w=A.shape; N=10; R=26
fc=.56; c=.25; T=dict(coma_y=.045,coma_x=-.030,tref_y=.020,tref_x=-.015,sph=-.030,sph2=.010)
if tag=='null': T={k:0. for k in T}
G=384; dx=1/6.                                          # six samples a pixel, 64 px wide
f=np.fft.fftfreq(G,dx)
def cover(fc):                                          # the hard iris, each cell of the grid by its covered share
    s=(np.arange(8)+.5)/8-.5; d=f[1]; out=np.zeros((G,G)); 
    for a in s:
        for b in s: out+=(np.hypot(f[:,None]+a*d,f[None]+b*d)<=fc/2)
    return out/64
C5=[(.90,.12),(.95,.23),(1.,.3),(1.05,.23),(1.10,.12)]; Cv=[cover(fc/b) for b,_ in C5]
def cr(t): t=abs(t); return np.where(t<1,1.5*t**3-2.5*t**2+1,np.where(t<2,-.5*t**3+2.5*t**2-4*t+2,0.))
frac=rng.random((K,2))
def star(p):
    out=np.zeros((2*N+1,64,64)); yy,xx=np.mgrid[:G,:G]; q=np.hypot(np.minimum(yy,G-yy),np.minimum(xx,G-xx))*dx; src=np.clip((p['rad']-q)/dx+.5,0,1); src/=src.sum(); Sf=np.fft.fft2(src); bx=np.sinc(f)
    for (b,wt),cv in zip(C5,Cv):
        y=f[:,None]/(fc/b/2); x=f[None]/(fc/b/2); r2=x*x+y*y; s=np.sqrt
        W=(T['coma_y']*s(8)*(3*r2-2)*y+T['coma_x']*s(8)*(3*r2-2)*x+T['tref_y']*s(8)*(3*x*x*y-y**3)+T['tref_x']*s(8)*(x**3-3*x*y*y)+T['sph']*s(5)*(6*r2*r2-6*r2+1)+T['sph2']*s(7)*(20*r2**3-30*r2*r2+12*r2-1)
           +p['a0']*s(6)*(x*x-y*y)+p['a1']*s(6)*2*x*y)
        amp=np.sqrt(np.exp(-((x-p['lx'])**2+(y-p['ly'])**2)/2/p['lw']**2))*cv
        for j in range(2*N+1):
            a=np.fft.ifft2(amp*np.exp(2j*PI*(W+c*(j-N-p['f'])*r2)/b)); I=np.abs(a)**2; I/=I.sum()
            fy,fx=frac[(p['k']+j-N)%K]; O=np.fft.fft2(I)*Sf*np.outer(bx,bx)
            out[j]+=0
            I=np.zeros((64,64)); 
            for iy in range(-1,3):                      # photosites at whole pixels less the plane's fraction, then the cubic back onto the grid
                for ix in range(-1,3):
                    k=cr(iy-fy)*cr(ix-fx); sh=np.exp(2j*PI*(f[:,None]*(iy-fy-p['y'])+f[None]*(ix-fx-p['x']))); g=np.fft.ifft2(O*sh).real; g=np.roll(g,(G//2,G//2),(0,1))[::6,::6]; I+=k*g
            out[j]+=wt*I*36
    return out
# quiet places: far from bright points
far=cv2.distanceTransform((top<np.percentile(top,90)).astype(np.uint8),cv2.DIST_L2,5); quiet=cv2.GaussianBlur(top,(0,0),12); 
from scipy.ndimage import maximum_filter
M=24; pos=[]; cand=np.argwhere((far>9)&(arg>N+1)&(arg<K-N-2)); rng.shuffle(cand)
for y,x in cand:
    if R+4<y<h-R-4 and R+4<x<w-R-4 and all(np.hypot(y-a,x-b)>45 for a,b in pos): pos.append((y,x))
    if len(pos)==M: break
P=np.empty((M,2*N+1,2*R+1,2*R+1),np.float32); truth=[]
for i,(y,x) in enumerate(pos):
    k=int(arg[y,x]); p=dict(k=k,y=rng.uniform(-.5,.5),x=rng.uniform(-.5,.5),f=rng.uniform(-.8,.8),a0=rng.normal(0,.035),a1=rng.normal(0,.035),lx=rng.normal(0,.35),ly=rng.normal(0,.35),lw=rng.uniform(.7,1.4),rad=rng.uniform(.4,2.0),flux=10**rng.uniform(4.6,6.0))
    s=star(p)[:,32-R:33+R,32-R:33+R]*p['flux']; real=np.asarray(A[k-N:k+N+1,y-R:y+R+1,x-R:x+R+1]); P[i]=real+s+rng.normal(size=s.shape)*np.sqrt(np.maximum(s,0)*.183*.65); truth.append(p)
np.savez(f'../m/made-{tag}.npz',P=P,truth=truth,T=T,fc=fc,c=c,pos=pos,N=N); print('made',P.shape,'ground under them',np.median(P[:,N]).round(1))
