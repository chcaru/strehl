"""Each eye's own light for each glint, read from the two depth-free linear views, in the frequencies that can carry left and
right (within 40 degrees of sideways). Views are laid back on the centre by the depth, then local energy is compared."""
import numpy as np, cv2, scipy.fft as F
from eyes import *
def cone(h,w,deg=40,lo=.25,across=True):
    wy,wx=2*np.pi*F.fftfreq(h)[:,None],2*np.pi*F.rfftfreq(w)[None]; q=np.hypot(wx,wy)+1e-6; t=np.degrees(np.arctan2(*((np.abs(wy),np.abs(wx)) if across else (np.abs(wx),np.abs(wy))))); return (1/(1+np.exp((t-deg)/3))*(1-np.exp(-(q/lo)**2/2))*np.exp(-(q/2.2)**4)).astype(np.float32)
def energy(V,z,r,u,k0,sig=2.2,across=True,deg=40):
    h,w=V.shape; f=F.irfft2(F.rfft2(V,workers=4)*cone(h,w,deg,across=across),(h,w),workers=4).astype(np.float32); yy,xx=np.mgrid[:h,:w].astype(np.float32); s=float(r)*(z-float(k0))
    b=cv2.remap(f,(xx-float(u[0])*s).astype(np.float32),(yy-float(u[1])*s).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT); return cv2.GaussianBlur(b*b,(0,0),sig)
def linear(A,r,k0,us,zs,ws,c=None,reg=.3,E=None):
    E=E or Eyes(A,r); E.k0=k0; S=E.sum(us,c); return [E.back(s*np.conj(H)/(np.abs(H)**2+reg)).astype(np.float32) for s,H in ((s,E.filt(u,zs,ws)) for s,u in zip(S,us))]
