"""Views through one point u of the lens's aperture, from placed focus planes. No depth map.

Plane k holds the light of a point sharp at plane z, that crossed the aperture at u, at x0 + r u (k - z); r is the radius of
the lens's disc a plane (px), u lies in the unit disc. Plane k moved by -r u k therefore lays all of u's light on one
place. The sum of all moved planes is the view through u, blurred by one filter that is the same at every depth:
    H(w) = sum over k of  A(r w (k - z)) e^(i r w.u (k - z))   ->   2 pi / (r |w|) * chord(u.w/|w|)
(A: the transform of the filled aperture, 2 J1(q)/q.) Each frequency w sees the light on the line across the
aperture through u at right angles to w: so upright edges of a glint's picture carry left and right truly, level edges
cannot. Shift and sum: Levin and Durand 2010; the chord in place of a constant is what lets u leave the centre."""
import numpy as np, scipy.fft as F
from scipy.special import j1
WORK=4
def jinc(q): q=np.maximum(np.abs(q),1e-6); return 2*j1(q)/q
class Eyes:
    def __init__(s,A,r,pad=60,dtype=np.float32,channels=None,ks=None):
        """A: planes [k,i,j,c] or [k,i,j]"""
        s.r=r; s.ks=np.arange(len(A)) if ks is None else np.asarray(ks); a0=np.asarray(A[0]); s.h,s.w=a0.shape[:2]; s.pad=pad
        s.H,s.W=F.next_fast_len(s.h+2*pad,True),F.next_fast_len(s.w+2*pad,True); s.wy=(2*np.pi*F.fftfreq(s.H))[:,None].astype(np.float32); s.wx=(2*np.pi*F.rfftfreq(s.W))[None].astype(np.float32); s.q=np.hypot(s.wx,s.wy)
        s.A=A
    def sum(s,us,c):
        """moved and summed, one spectrum for each u"""
        S=[np.zeros((s.H,s.W//2+1),np.complex64) for _ in us]; k0=s.ks.mean() if not hasattr(s,'k0') else s.k0; s.k0=k0
        for i,k in enumerate(s.ks):
            p=np.asarray(s.A[k]); p=p if p.ndim==2 else p[...,c]; p=np.pad(p,((s.pad,s.H-s.h-s.pad),(s.pad,s.W-s.w-s.pad)),'reflect'); f=F.rfft2(p.astype(np.float32),workers=WORK)
            for S_,u in zip(S,us):
                ph=np.exp(1j*s.r*(k-k0)*u[0]*s.wx)*np.exp(1j*s.r*(k-k0)*u[1]*s.wy) if u[1] else np.exp(1j*s.r*(k-k0)*u[0]*s.wx); S_+=f*ph.astype(np.complex64)
        return S
    def filt(s,u,zs,ws):
        """H for a surface spread over planes zs with weights ws (planes really there, so the ends count)"""
        lo,hi=s.ks.min(),s.ks.max(); st=s.ks[1]-s.ks[0]; d=np.arange(lo-hi,hi-lo+1,st); c=np.array([sum(w for z,w in zip(zs,ws) if lo<=z+e<=hi) for e in d]); a=s.r*(u[0]*s.wx+u[1]*s.wy)
        H=np.zeros((s.H,s.W//2+1),np.complex64)
        for e,w in zip(d,c):
            if w>0: H+=(w*jinc(s.r*e*s.q)*np.exp(1j*a*e)).astype(np.complex64)
        return H
    def back(s,V): return F.irfft2(V,(s.H,s.W),workers=WORK)[s.pad:s.pad+s.h,s.pad:s.pad+s.w]
