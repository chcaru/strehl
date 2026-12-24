"""Inside Keep against the key-off picture, Relief 1; ground let through by depth."""
from seam import *
for k in sys.argv[1:]:
    s='-k' if k=='p6' else ''; N,K,F=rd(k+'-none-r'+s),rd(k+'-keep-r'+s),rd(k+'-off-r')
    for w in ('inside','cross','careless'):
        M=inside(poly(k+'-keep',w)); d=depth(M); a=d>66; u=np.abs(K.astype(np.int32)-F).max(-1); zN,zK=(N==0).all(-1),(K==0).all(-1)
        i=np.where(a,u,0).argmax(); y,x=np.unravel_index(i,u.shape)
        print(k,w,'px %d | exact black %.3f -> %.3f %% | whole share: against key off, largest %d mean %.2f codes of 65535 at x %d y %d'%(M.sum(),100*zN[M].mean(),100*zK[M].mean(),u[a].max(),u[a].mean(),x,y),flush=True)
        # stops, on lit pixels
        lk,lf=lin(K)@L,lin(F)@L; ok=a&(lf>1e-4); e=np.abs(np.log2(np.maximum(lk,1e-9)/np.maximum(lf,1e-9))); 
        if ok.any(): j=np.where(ok,e,0).argmax(); y,x=np.unravel_index(j,e.shape); print('    stops: p99.9 %.4f worst %.3f at x %d y %d'%(np.percentile(e[ok],99.9),e[ok].max(),x,y))
