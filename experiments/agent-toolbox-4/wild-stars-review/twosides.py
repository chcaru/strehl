"""python twosides.py : does the scarab's lens (f/5.6) foretell lane W2's table (dragonfly, f/5.6 by its EXIF): how much detail is left d planes above and below focus? (T3)
W2's number, re-made from the model in W2's own way: ring mean of Re(H_d conj H_0) over ring mean of |H_0|^2, H_0 at the plane of most detail. One free number each: the focus step a plane.
Lenses: perfect; W1's; W1's with only its even part (spherical); only its odd part; W1's with focus turned round."""
from chain import *; from lens import psf
import torch
z=np.load('G:/strehl-work/tb4-wild-peel/out/blur.npz'); DZ=60; T=96; q=torch.load('G:/strehl-work/tb4-wild-stars/m/gpu-scarab-g.pt',weights_only=False)['R']['all'][0]; W=q['W'].clone(); fc=float(q['fc'])*.78
f=np.fft.fftfreq(64); rho=np.hypot(f[:,None],f[None]); rings=[1/32,1/24,1/16,1/10,1/7]; ds=np.array([-20,-16,-12,-8,-4,4,8,12,16,20])
def table(W,c,fc=fc):
    s=dict(xy=torch.zeros(1,2),f=torch.zeros(1),am=torch.zeros(1,5),size=torch.tensor([.3])); s['as']=torch.zeros(1,2); H=lambda js:np.fft.fft2(psf(fc,1.,W,s,torch.tensor(js,dtype=torch.float32))[0].numpy())
    j0=np.linspace(-.6,.6,25); m=(rho>.08)&(rho<.2); e=(abs(H(j0))**2*m).sum((1,2)); b=j0[e.argmax()]; H0=H([b])[0]; Hd=H(b+c*ds); out=[]
    for k in range(len(ds)): X=(Hd[k]*np.conj(H0)).real; out.append([(X*w).sum()/((abs(H0)**2)*w).sum() for w in [np.exp(-(rho-r)**2/2/.006**2) for r in rings]])
    return np.array(out)
f96=np.arange(50)/T; meas={k:np.array([[np.interp(r,f96,z[k][DZ+d]) for r in rings] for d in ds]) for k in ('lower','upper')}; both=(meas['lower']+meas['upper'])/2
E=W.clone(); E[2:6]=0; E[7:11]=0; O=W.clone(); O[6]=0; O[11]=0; print('the two wings differ from each other by rms',np.sqrt(((meas['lower']-meas['upper'])**2).mean()).round(3))
diff=lambda t:t[len(ds)//2:]-t[:len(ds)//2][::-1]
for nm,L,sg in (('perfect',W*0,1),('W1',W,1),('W1, focus turned round',W,-1),('W1 even part only',E,1),('W1 odd part only',O,1)):
    r=[(np.sqrt(((table(L,sg*c)-both)**2).mean()),c) for c in np.linspace(.1,.4,31)]; e,c=min(r); t=table(L,sg*c); print(f'{nm:24s} rms miss {e:.3f} at {c:.2f} waves a plane; 12 planes above less below, by size:',(t[7]-t[2]).round(2).tolist(),'| signs right over all five distances',int((np.sign(diff(t))==np.sign(diff(both)))[abs(diff(both))>.04].sum()),'of',int((abs(diff(both))>.04).sum()))
print('measured, above less below at 12, by size (repeat 32 24 16 10 7 px)',(both[7]-both[2]).round(2).tolist()); print('above',both[7].round(2),'below',both[2].round(2)); t=table(W,.2); 
