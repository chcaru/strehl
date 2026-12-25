"""Who wins under a form at given places, and why. WIN NP python lookform.py <form> x,y ..."""
import sys, numpy as np, torch, replay as r, forms as F, light as l
fm=sys.argv[1]; P=[tuple(map(int,a.split(','))) for a in sys.argv[2:]]; s=F.Run([fm]); w=s.w; X0,Y0=w.where(0,0); T=torch.from_numpy
done=torch.load(r.G/f'out/pre-{fm}.pt'); s.out[fm]=list(done)+s.L0[len(done):]
R={fm:{j:s.picture(fm,j) for j in range(1,6)}}
def at(a,x,y,k): u=np.rot90(np.asarray(a),1); return float(u[min((y-Y0)//2>>k,u.shape[0]-1),min((x-X0)//2>>k,u.shape[1]-1)])
rows={(k,p):[] for k in range(3) for p in P}
for q,(num,p,*_x) in enumerate(r.frames(w)):
    g=r.gauss(r.lift(p),4)
    for k in range(3):
        wt=T(np.array(s.weigh(k,q))); f=s.factor(fm,q,k,R,g[k][l.GREEN])
        for pt in P: rows[k,pt].append((at(wt*f,*pt,k),at(wt,*pt,k),at(f,*pt,k),num,at(g[k][l.GREEN],*pt,k),[at(s.gs[j][q],*pt,j) for j in range(k+1,6)]))
for pt in P:
    print('==',pt)
    for k in range(3):
        v=rows[k,pt]; S=sum(x[0] for x in v) or 1; o=sorted(v,reverse=True)[:4]+[x for x in v if x[3] in (84,95)]
        print(' %d px, picture so far'%(2<<k),['%.0f'%at(R[fm][j],*pt,j) for j in range(k+1,6)])
        for x in o: print('    plane %d share %.3f weight %.1e factor %.1e own %.0f, larger'%(x[3],x[0]/S,x[1],x[2],x[4]),['%.0f'%z for z in x[5]])
