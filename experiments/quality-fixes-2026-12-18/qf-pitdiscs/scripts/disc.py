"""The disc itself, by region growing in the baseline: flat (written by the darkest plane) and lit; its edge taken off. Shown as text and picture."""
import numpy as np, replay as r, cv2
from scipy import ndimage as nd
from bench.detail import picture
import measure as M
w=r.window(); base=np.load(r.G/'out/my-rule.npy').astype(float); lo=r.upright(w,np.load(r.G/'out/lo.npy'))
S={'P1':((4900,3530,4990,3625),(4955,3562),100),'P2':((4560,3775,4615,3840),(4590,3800),120)}
for p,(b,(x,y),t) in S.items():
    s=M.at(b,0); g=base[s][...,1]; flat=np.abs(g-lo[s][...,1])<1e-3; lit=nd.gaussian_filter(g,1)>t
    m=nd.binary_closing(flat&lit,iterations=2)&lit&(nd.gaussian_filter(g,3)<400); m=nd.binary_opening(m,iterations=2); lab,_=nd.label(m); m=lab==lab[y-b[1],x-b[0]]; m=nd.binary_erosion(nd.binary_fill_holes(m),iterations=2)
    print(p,m.sum(),'flat share in it',flat[m].mean()); np.savez(r.G/f'out/disc-{p}.npz',m=m,box=np.array(b))
    sh=w.planes[{'P1':84,'P2':97}[p]][s]; i=[picture(v*np.array([2,1,1.6]),0,700).copy() for v in (sh,base[s])]
    e=m^nd.binary_erosion(m); k=[q.copy() for q in i]; [q.__setitem__(e,(255,0,255)) for q in k]
    cv2.imwrite(str(r.G/f'out/disc-{p}.png'),np.concatenate([*i,*k],1).repeat(5,0).repeat(5,1)[...,::-1])
