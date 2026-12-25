"""The greatest held evidence at 8 to 128 px: on the ground beside the animal, on the floors of the pits, at real thin things."""
import json, numpy as np, replay as r, ring12 as q
w=r.window(); g,d=q.ground(); X0,Y0=w.where(0,0); Q=lambda a:'5 %% %.2f, 25 %% %.2f, median %.2f, 75 %% %.2f, 95 %% %.2f'%tuple(np.quantile(a,(.05,.25,.5,.75,.95)))
areas=[('ground within 64 px',g&(d<=64)),('ground beyond',g&(d>64))]
if r.W=='beetle':
    import measure as M
    for p in ('P1','P2'): z=np.load(r.G/f'out/place-{p}.npz'); f=np.zeros(g.shape,bool); f[M.at(M.BOX[p],0)]=z['m']; areas.append((p,f))
f=np.zeros(g.shape,bool)
for p in json.load(open(r.G/'out/things.json')): f[p[0],p[1]]=True
areas.append(('thin things',f)); z=np.load(r.G/'out/blocks.npz'); import blocks as b
s,a=b.judge(q.A); ok=b.usable(z); flat=np.zeros(g.shape,bool); k=np.kron(ok&~((s>=.5)&(a>=.5))&(z['clamp']>.5),np.ones((24,24),bool)); flat[:k.shape[0],:k.shape[1]]=k; areas.append(('flat blocks',flat))
for j in (2,3,4,5,6):
    m=np.load(r.G/f'out/M{j}.npy'); u=np.rot90(m,1); u=u.repeat(2<<j,0).repeat(2<<j,1)[:g.shape[0],:g.shape[1]]
    for word,x in areas: print(r.W,'%3d px'%(2<<j),'%-20s'%word,Q(u[x]))
