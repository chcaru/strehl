"""Which planes a form takes at a place, by size: python who.py <window> "<expression>" x,y ..."""
import sys, green as g, forms; from forms import *
W=sys.argv[1]; G=g.Green(W); f=eval(sys.argv[2],dict(vars(forms),G=G)); f=f[0] if isinstance(f,tuple) else f; from common import window; X,Y=window({'cross':'scarab','eighteen':'scarab','nine':'beetle'}.get(W,W)).where(0,0); H=G.sh[0]
for a in sys.argv[3:]:
    x,y=map(int,a.split(',')); i,j=(y-Y)//2,(x-X)//2; r,c=j,H[1]-1-i; print((x,y),'core %.2f plane %d'%(float(G.core[r,c]) if hasattr(G,'core') else -1,int(G.at[r,c])))
    for k in range(6):
        rr,cc=min(r>>k,G.sh[k][0]-1),min(c>>k,G.sh[k][1]-1); w=np.array([float(G.w[k][q][rr,cc]) for q in range(G.n)]); F=np.array([float(f(q,k)[rr,cc]) for q in range(G.n)]); v=w*F; o=np.argsort(-w)[:2]; p=np.argsort(-v)[:3]; l=np.array([float(G.g[k][q][rr,cc]) for q in (*o[:1],*p[:1])]); t=np.argsort(-F)[:4]
        print('  %3d px today %s light %.0f | form %s share %s light %.0f | let in %s %s'%(2<<k,o,l[0],p,np.round(v[p]/max(v.sum(),1e-300),2),l[1],t,np.round(F[t],3)))
for k in (3,):
    e=G.held[k]; a=e[:,min(r>>k,G.sh[k][0]-1),min(c>>k,G.sh[k][1]-1)].numpy(); o=np.argsort(-a)[:14]; print('held 16 px',[(int(q),round(float(a[q]/a.max()),2)) for q in sorted(o)])
