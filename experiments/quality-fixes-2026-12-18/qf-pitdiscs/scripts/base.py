import numpy as np, replay as r, cv2
from bench.detail import picture
w=r.window(); x0,y0=w.where(0,0); a=[np.load(r.G/f'out/my-{n}.npy') for n in('plain','rule')]
for p,(x,y),k in(('P1',(4950,3580),83),('P2',(4587,3810),95)):
    s=np.s_[y-y0-70:y-y0+150 if p=='P1' else y-y0+70, x-x0-90:x-x0+90]; q=[w.planes[k][s],a[0][s],a[1][s]]
    i=picture(np.concatenate([v*np.array([2,1,1.6]) for v in q],1),0,700).repeat(4,0).repeat(4,1); cv2.imwrite(str(r.G/f'out/base-{p}.png'),i[...,::-1]); print(i.shape)
