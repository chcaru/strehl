import numpy as np, sys, cv2
sys.path.insert(0,'code_c')
from states import *
N=['0-merge','1-glints','2-haze','3-dust','4-curve','5-map','6-pure','7-ground']
S=[np.load(OUT+n+'.npy',mmap_mode='r') for n in N]; H,Wd=S[0].shape[:2]
body=np.zeros((H,Wd),bool)
# 1. what each step changed
for a,b,n in zip(S[:-1],S[1:],N[1:]):
    c=np.zeros(3); m=0; big=0
    for y in range(0,H,600):
        d=np.abs(a[y:y+600].astype(int)-b[y:y+600]).max(-1); c+= [(d>0).sum(),(d>257).sum(),(d>2570).sum()]
    print(n,'pixels changed at all %.2f %%, by over 1 of 255 %.2f %%, by over 10 %.2f %%'%tuple(100*c/(H*Wd)),flush=True)
# 2. the pile: every pane = the picture after its step, only where it changed something. Pressed flat = the last picture?
def pile(skip=()):
    out=np.array(S[0])
    for i in range(1,8):
        if i in skip: continue
        for y in range(0,H,600):
            a,b=S[i-1][y:y+600],S[i][y:y+600]; k=(a!=b).any(-1); out[y:y+600][k]=b[k]
    return out
print('pressed flat, all panes: pixels that differ from the chosen file', int((pile()!=S[7]).any(-1).sum()))
p=look(hand.FINISHED); T=framed(graded(p,matched=False)); np.save(OUT+'without-map.npy',T)
Q=pile((5,))
f=lambda x,y:100*(np.abs(x.astype(int)-y).max(-1)>257).mean()
print('map pane taken out of the PILE: moved against the chosen %.2f %%'%f(Q,S[7]))
print('map step switched OFF and run again: moved against the chosen %.2f %%'%f(T,S[7]))
