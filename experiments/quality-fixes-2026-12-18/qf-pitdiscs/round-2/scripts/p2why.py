"""Which size still keeps the texture of a pit from the sharp plane's? One size at a time from the sharp plane."""
import sys, numpy as np, torch, replay as r, cure as c, measure as M
w=r.window(); Pl={}
for num,p,*_ in r.frames(w):
    if num in (84,95): Pl[num]=r.lap(r.lift(p))[0]
L0=torch.load(r.G/'out/levels-rule.pt')
def sc(L,p,cl=True):
    raw,img=c.finish(L); v=r.upright(w,(img if cl else raw).numpy()); z=np.load(r.G/f'out/place-{p}.npz'); u=v[...,1][M.at(M.BOX[p],0)].astype(float); return '%.2f %.2f light %.0f/%.0f'%(*M.score(u,z['ref'],z['m']),u[z['m']].mean(),z['ref'][z['m']].mean())
for n in sys.argv[1:]:
    F=torch.load(r.G/f'out/levels-{n}.pt'); L=F+L0[len(F):]
    for p,s in (('P1',84),('P2',95)):
        print(n,p,'as is',sc(L,p),'| unclamped',sc(L,p,False),'|',' | '.join('%d px sharp: %s'%(2<<k,sc([Pl[s][j] if j==k else L[j] for j in range(8)],p)) for k in range(6)))
