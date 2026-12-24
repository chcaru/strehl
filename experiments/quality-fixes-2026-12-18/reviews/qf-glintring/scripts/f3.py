"""What F3 weighs: the author's own per-glint distances, split by how bright the glint is, and by its size against the plane's noise."""
import numpy as np, sys
for n in ['sternB','jav','gs','ggs','gw']:
    d=np.load(f'G:/strehl-work/qf-glintring/measure/{n}-ring.npz'); z=np.load(f'G:/strehl-work/qf-glintring/scan/{n}.npz')
    pk={(int(a),int(b)):c for a,b,c in zip(z['x'],z['y'],z['peak'])}
    ok=d['ok']; p=np.array([pk[int(a),int(b)] for a,b in zip(d['x'],d['y'])])
    D,Rg=d['default'],d['ring']; null=d['null']
    print(n,'median ratio %.3f'%(np.nanmedian(Rg[ok])/np.nanmedian(D[ok])),'null %.3f'%(np.nanmedian(null[ok])/np.nanmedian(D[ok])),'| medians D %.4f R %.4f'%(np.nanmedian(D[ok]),np.nanmedian(Rg[ok])))
    q=np.quantile(p[ok],[0,.25,.5,.75,.9,1]); 
    for a,b in zip(q[:-1],q[1:]):
        w=ok&(p>=a)&(p<=b); print('   peak %.3f..%.3f n %4d  ratio %.3f  ring worse share %.3f  mean D %.4f mean R %.4f  p95 D %.4f p95 R %.4f'%(a,b,w.sum(),np.nanmedian(Rg[w])/np.nanmedian(D[w]),(Rg[w]>D[w]).mean(),np.nanmean(D[w]),np.nanmean(Rg[w]),np.nanpercentile(D[w],95),np.nanpercentile(Rg[w],95)))
