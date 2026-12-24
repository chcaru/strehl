"""The same rule on a beetle whose own dark thorax the key takes (Sternocera)."""
from cure import *
a=rd('stern-none')
for w,n in (('inside','stern-keep'),('careless','stern-careless')):
    b=rd(n); M=inside(poly(n,w)); Z=run('stern '+w,a,b,M)
    f=rd('stern-off'); d=(b!=a).any(-1); print(w,'changed',d.sum(),'outside the outline',(d&~M).sum(),'inside: against key off largest',np.abs(b.astype(int)-f)[depth(M)>90].max())
