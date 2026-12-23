"""case 3: the beetle's yellow patch (picture 2134,1046, level-0 555,523 of crop r1). Green, DN, today's fold with planes left out."""
import numpy as np, glob, os
from jobs import S,D
g=[4,1,2,11]; W,H=1280,1152; y,x=523,555
def rd(p): return np.fromfile(p,np.float32).reshape(-1,H,W)
s=np.s_[y-4:y+5,x-4:x+5]
T=rd(D['jav'][0]+'/finish3-r1.f32'); print('render: %.1f'%T[g].mean(0)[s].mean(), 'by plane', np.round([T[c][s].mean() for c in range(12)],1))
for j in (0,4,8,16,39,58,60,62,64,66): a=rd(D['jav'][0]+f'/p2-f{j:03d}-r1.f32'); print('plane',j,'%.1f'%a[g].mean(0)[s].mean(),end=' | ')
print()
N=rd(S/'out/B-j1-none.f32')[g].mean(0)
for p in sorted(glob.glob(str(S/'out/B-j1-*.f32'))):
    a=rd(p)[g].mean(0); c=np.abs(np.log((a+8)/(N+8))); print('%-14s %.1f DN | picture changed over 5 %% at %.1f %% of px'%(os.path.basename(p)[5:-4],a[s].mean(),100*(c>.05).mean()))
