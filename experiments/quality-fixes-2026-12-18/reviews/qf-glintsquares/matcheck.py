import numpy as np
from rl import *
print(OUT_FROM_CAM.round(4).tolist())
for p,(a,b) in MASTERS.items():
    A,B=master(a),master(b); d=(np.asarray(A[3000:3800],float)-np.asarray(B[3000:3800],float)).reshape(-1,3)
    d=d[np.abs(d).max(1)>.02]
    c=d@CAM_FROM_OUT.T
    print(p,len(d),'camera rms of the difference R G B',np.sqrt((c**2).mean(0)), 'max |G|',np.abs(c[:,1]).max())
