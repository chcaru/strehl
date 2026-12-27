import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, tifffile
r=60; x,y=4595+44,977-181; g=lambda f: tifffile.imread(f)[y-r:y+r,x-r:x+r].astype(int)
c=dict(two='news/two/out/green-scarab-other.tif', one='news/one/out/other-2.tif', second='G:/strehl-work/finals-2026-12-26-second-read/green-scarab-a2.tif', remake='G:/strehl-work/tb-finish/keep/newer-merge/a2.tif')
c={k:g(v) for k,v in c.items()}
for a in ('two','one'):
    for b in ('second','remake'): d=np.abs(c[a]-c[b]).max(-1); print(a,'against',b,'px over 1 code:',int((d>257).sum()),'most',round(d.max()/257,1))
