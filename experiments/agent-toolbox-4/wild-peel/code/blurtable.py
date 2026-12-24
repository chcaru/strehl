"""The measured blur as a table: signed planes of defocus by frequency, for peel.py"""
import numpy as np, torch
class Measured:
    def __init__(s,path='out/blur.npz',DZ=60,far=160):
        q=np.load(path); H=.5*(q['lower']+q['upper'])[:,:50]; H[:,0]=1; r=np.arange(50)/96.
        H[:,1]=np.minimum(H[:,1],1.02)
        H=np.clip(H,-1,1.08)
        H=np.apply_along_axis(lambda v:np.convolve(np.pad(v,1,mode='edge'),[.25,.5,.25],'valid'),0,H); H[DZ]=1
        full=np.zeros((2*far+1,50),np.float32)                 # beyond 60 planes the same shape, wider
        for d in range(-far,far+1):
            if abs(d)<=DZ: full[d+far]=H[d+DZ]
            else: full[d+far]=np.interp(r*abs(d)/DZ,r,H[DZ+DZ*np.sign(d)],right=0)
        s.t=torch.as_tensor(full); s.far=far; s.d=1/96.
    def __call__(s,dz,rho):
        a=(dz+s.far).clamp(0,2*s.far-.001); b=(rho/s.d).clamp(max=48.999); i=a.floor().long(); j=b.floor().long(); u=a-i; v=b-j; t=s.t
        return (1-u)*((1-v)*t[i,j]+v*t[i,j+1])+u*((1-v)*t[i+1,j]+v*t[i+1,j+1])
