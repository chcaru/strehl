import numpy as np
def dark(v,c=0):
    z=v[...,c]; k=np.stack([np.roll(z,1,0),np.roll(z,-1,0),np.roll(z,1,1),np.roll(z,-1,1)]).min(0); return (z<.4*k)&(k>500/14848)
