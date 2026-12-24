from an import *
for k,n,c,w in (('p4','p4-none-r','p4-keep-r','careless'),('dfly','dfly-none-r','dfly-keep-r','careless'),('p6','p6-none-r-k','p6-keep-r-k','careless'),('stern','stern-none','stern-careless','careless')):
    a,b=rd(n),rd(c); M=depth(inside(poly(k+'-keep' if k!='stern' else c,w)))>80; m=M&(a==0).all(-1); v=b[m].max(-1)/257.
    print(k,w,'ground given back px',m.sum(),'brightest channel, codes of 255: median %.1f p95 %.1f'%(np.median(v),np.percentile(v,95)))
