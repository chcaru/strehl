"""hunt3.py: the author's hunt on his own crop, with faults his plants left out: where the reference is not firm, darker, weaker, smaller, larger."""
import numpy as np,io,contextlib
src=open('C:/strehl-scratch/impl/qf-agenttools/part2/hunt.py').read().split("for name,p in")[0]
exec(src)
print('places the author could plant on (firm, agreeing, lit): %.1f %% of the crop'%(100*len(ok)/N/N))
def where(m): return np.argwhere(m)
agree=np.abs(np.log((P+8)/(S+8)))<.1
sets=dict(author=(best>.08)&agree&(P>60), anywhere=np.ones_like(P,bool), dark=(P<60), weak=(best<.03))
r2=np.random.default_rng(11)
def trial(m,k,rad,n=60):
    p=where(m); pick=p[r2.integers(0,len(p),n)]; got=0; rk=[]
    for q in range(0,n,12):
        A=P.copy()
        for y,x in pick[q:q+12]:
            d=(yy-y)**2+(xx-x)**2<=rad*rad; A[d]=A[d]*k
        h=hunt(A)
        for y,x in pick[q:q+12]:
            i=[i+1 for i,c in enumerate(h) if c[3]-6<=x<c[4]+6 and c[5]-6<=y<c[6]+6 and (c[2]>1)==(k>1)]
            if i: got+=1; rk.append(i[0])
    return got,n,np.median(rk) if rk else None
for name,k,rad in (('author',2.5,9),('author',1.5,9),('author',.5,9),('author',2.5,2),('author',2.5,30),('anywhere',2.5,9),('dark',2.5,9),('weak',2.5,9)):
    print('%-9s light x %.1f radius %2d: found %d of %d, median rank %s'%(name,k,rad,*trial(sets[name],k,rad)))
base=hunt(P); print('no plant: %d candidates'%len(base))
# placebo: how often is a random place inside some candidate's box at all
p=r2.integers(0,N,(4000,2)); print('a random place already lies in some candidate box: %.1f %%'%(100*np.mean([any(c[3]-6<=x<c[4]+6 and c[5]-6<=y<c[6]+6 for c in base) for y,x in p])))
