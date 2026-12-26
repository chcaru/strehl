"""E. The kept noise of planes with their own shorter exposure (even in the list) and of planes that borrow (odd), at the same filled light, over the long exposure's own noise at that light; and the real noise of both in the same unit (planenoise.py's reading, 0.43 of the kept, times it). Beetle: also which kind wins by light.   python -B borrowed.py <subject>"""
from lib4 import *
from mine import guard
guard(6); n=sys.argv[1]; h=head(n); w,hh=h['rect'][2:]; N=w*hh; f=open(B/'store3'/n/'planes.bin','rb'); own=lambda l:.5*(1.78+.404*np.maximum(l,0)); T={}
def block(b):
    f.seek(b[0]); l=b[1]
    if l>N: return np.frombuffer(f.read(4*N),'<f4')
    p=np.frombuffer(f.read(2*N),'<u2').astype('f4'); i=np.frombuffer(f.read(4*l),'<u4'); p[i]=np.frombuffer(f.read(4*l),'<f4'); return p
for i,fr in enumerate(h['frames']):
    b=fr['blocks']; g=.5*(block(b[1])+block(b[2])); q=block(b[12])/own(g)
    for lo,hi in ((9000,14000),(14000,20000),(20000,40000),(40000,2e5)):
        k=(g>lo)&(g<hi)
        if k.sum()>200: T.setdefault((lo,i%2),[]).append((np.median(q[k]),k.sum(),(q[k]>1.02).mean()))
for (lo,o),v in sorted(T.items()): v=np.array(v); print('%s over %6d DN, %s: kept noise power over the long exposure\'s, middle of %d planes %.2f (tenths %.2f to %.2f); filled %.0f %%'%(n,lo,('own','borrowed')[o],len(v),np.median(v[:,0]),*np.quantile(v[:,0],(.1,.9)),100*np.median(v[:,2])))
