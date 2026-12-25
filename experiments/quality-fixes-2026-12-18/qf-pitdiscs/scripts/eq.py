import numpy as np, replay as r
w=r.window(); lo=r.upright(w,np.load(r.G/'out/lo.npy')); X,Y=3072,2560
for n in('plain','rule'):
    a=np.load(r.G/'out/plain.npz')['light'] if n=='plain' else np.load(r.G/'out/my-rule.npy')
    raw=r.upright(w,np.load(r.G/f'out/raw-{n}.npy'))
    for p in('P1','P2'):
        z=np.load(r.G/f'out/disc-{p}.npz'); b=z['box']; s=np.s_[b[1]-Y:b[3]-Y,b[0]-X:b[2]-X]; m=z['m']
        print(n,'(engine fold)' if n=='plain' else '(replica)',p,'disc of %d px: equal to the darkest plane, R G B'%m.sum(),np.round((np.abs(a[s]-lo[s])[m]<1e-3).mean(0),3),'mean light',np.round(a[s][m].mean(0)),'before the clamp',np.round(raw[s][m].mean(0)),'sharp plane',np.round(w.planes[{'P1':84,'P2':95}[p]][s][m].mean(0)))
