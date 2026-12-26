"""The variance block of a kept plane against the injected model of the long exposure at the plane's own light, size by size: how far over it lies where no shorter exposure is in it."""
from merge import *
from scipy import ndimage as nd
for arm in ('today','mend'):
    w=Kept(arm)
    for q in (30,90,126,138,170):
        d=w._read(q); L=.5*(d[1]+d[2]); V=d[-1]; calm=~nd.binary_dilation(d[:12].max(0)>9000,np.ones((3,3)),8)
        A=np.stack([np.ones(calm.sum()),np.maximum(L[calm],0)],1); f=np.linalg.lstsq(A,V[calm],rcond=None)[0]
        G_,H=R.gaussian(L,6),R.gaussian(V,6); c=calm.astype('f4'); C=R.gaussian(c,6); line=''
        for k in range(6):
            x=(H[k]/(f[0]+f[1]*np.maximum(G_[k],0)))[C[k]>.999]; line+=' %d: %.3f %.3f %.3f;'%(k,x.min(),np.percentile(x,99.9),x.max())
        r=V/(f[0]+f[1]*np.maximum(L,0)); print(arm,q,'fit %.4f + %.5f L'%tuple(f),'| over model, least, 99.9 %, most by size:',line,'| samples over 1.2 times %d, median there %.1f'%((r>1.2).sum(),np.median(r[r>1.2]) if (r>1.2).any() else 0))
