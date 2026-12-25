import numpy as np, replay as r, measure as M
H=r.HOME/'run'
for n in ('beetle','P1rim','P1lot','P2rim','P2other','P2b'):
    f=H/n/'engine-rule.npz'
    if not f.exists(): continue
    e=np.load(f)['light'][...,1].astype(float); print(n,' '.join('%s strength %.2f alike %.2f light %.0f %s;'%(p,*M.score(e[M.at(b,0)],z['ref'],z['m']),e[M.at(b,0)][z['m']].mean(),'pass' if min(M.score(e[M.at(b,0)],z['ref'],z['m']))>=.5 else 'FAIL') for p,b in M.BOX.items() for z in [np.load(r.G/f'out/place-{p}.npz')]))
