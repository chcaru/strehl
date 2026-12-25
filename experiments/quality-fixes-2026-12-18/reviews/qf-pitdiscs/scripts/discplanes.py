import numpy as np, replay as r, measure as M
w=r.window()
for p,b in M.BOX.items():
    z=np.load(r.G/f'out/place-{p}.npz')['m']; L=[]
    for k in range(131):
        v=w.planes[k][...,1][M.at(b,0)][z]; L.append(v.mean())
    np.save(r.G/f'out/disclight-{p}.npy',L); print(p,' '.join('%d:%.0f'%(k,v) for k,v in enumerate(L)))
