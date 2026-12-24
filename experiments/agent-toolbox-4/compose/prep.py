"""Small copies of the states and masks (2,400 px high), linear light, and what each step did there."""
import sys; sys.path.insert(0,'code_c')
import numpy as np, cv2
from states import OUT, framed
from see import small, dec, enc
N=['0-merge','1-glints','2-haze','3-dust','4-curve','5-map','6-pure','7-ground']
for n in N: np.save('small/%s.npy'%n, small(np.load(OUT+n+'.npy',mmap_mode='r'),2400).astype(np.float32))
A='G:/strehl-work/agent-develop-cyphogastra/'
f=lambda a: cv2.resize(framed(a),(1839,2400),interpolation=cv2.INTER_AREA)
al=np.load(A+'m/floor/alpha.npy',mmap_mode='r'); cut=np.load(A+'m/floor/cut2.npy',mmap_mode='r')
np.save('small/alpha.npy',f((al/255.*(1-cut/255.)).astype(np.float32)))
fill=cv2.imread(A+'m/floor/fill2.png',0); print(fill.shape,fill.max()); np.save('small/fill.npy',f((fill>0).astype(np.float32)))
m=cv2.resize(np.load(OUT+'map4.npy'),(6336,9504),interpolation=cv2.INTER_LINEAR); np.save('small/map.npy',f(m))
S=[np.load('small/%s.npy'%n) for n in N]; print(S[0].shape)
# dust pane out of the pile: does the dust come back?
F=[np.load(OUT+n+'.npy',mmap_mode='r') for n in N]; k=framed(fill)>0
out=np.array(F[0])
for i in (1,2,4,5,6,7):
    for y in range(0,8412,600):
        a,b=F[i-1][y:y+600],F[i][y:y+600]; c=(a!=b).any(-1); out[y:y+600][c]=b[c]
print('dust pane out of the pile: of %d covered pixels, back to dust %.2f %%'%(k.sum(),100*(out[k]!=F[7][k]).any(-1).mean()))
