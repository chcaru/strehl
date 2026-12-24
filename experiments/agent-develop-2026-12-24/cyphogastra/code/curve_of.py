import numpy as np, tifffile, sys
from see import dec
from grade import norm
from where import D,W
m=np.load(D+'up.npy',mmap_mode='r')[::3,::3]*14848; a=np.load(D+'alpha.npy')[::3,::3]>250
l=np.log2(norm(np.asarray(m,np.float32))+3)[a]
for f in sys.argv[1:]:
    t=dec(tifffile.imread(f)[::3,::3].astype(np.float32)/65535)[a]; y=t@np.array([.2126,.7152,.0722],np.float32); L=np.where(y>.008856,116*np.cbrt(y)-16,903.3*y)
    print(f, 'median L', np.median(L).round(1)); print([(k,round(float(np.median(L[abs(l-k)<.25])),1),round(float(np.percentile(L[abs(l-k)<.25],90)-np.percentile(L[abs(l-k)<.25],10)),1)) for k in range(3,18)])
print('light hist', [(k,round(100*float((abs(l-k)<.5).mean()),2)) for k in range(1,19)])
