"""python pits.py : black pits a restoration makes: pixels under half the darkest neighbour of the plain merge, on lit skin"""
import numpy as np
from scipy.ndimage import minimum_filter
z=np.load('../m/scarab-rest.npz'); L={k:z[k].astype(np.float32).mean(-1) if z[k].ndim==3 else z[k] for k in z.files if z[k].ndim>=2}; print({k:v.shape for k,v in L.items()})
n=L['none']; lit=n>np.percentile(n,40); mn=minimum_filter(n,3)
for k,v in L.items(): 
    if v.shape==n.shape: print(k,'pits, per cent of lit pixels: %.3f'%(100*((v<.5*mn)&lit).sum()/lit.sum()))
