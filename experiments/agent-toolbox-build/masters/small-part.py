"""How small may a wrong part be? Squares of the cure's master, and of the fold without `whole`, in the new master, against the kept folds of the new switches."""
from lie1 import *
sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb-masters/scripts'); import bench; import types
L=sys.modules['bench.lies_on']; got={}
for n in WIN:
    x,y,w,h=where(n); c=np.s_[64:-64,64:-64]; F={k:np.array(np.load(GL+f'{k}2-{n}.npy',mmap_mode='r')[c]) for k in('both','on','cure')}; g=lambda p: strip(p,x+64,y+64,w-128,h-128); n_,c_=g(N),g(C); f=F['both']
    r=np.random.default_rng(1); lit=[(int(a),int(b)) for a,b in r.integers(0,(h-128-300,w-128-300),(400,2)) if np.median(f[a:a+300,b:b+300,1])>.004][:4]
    for s in (300,120,60):
        for what,o in (('cure',c_),('on',F['on'])):
            for a,b in lit:
                m=n_.copy(); m[a:a+s,b:b+s]=o[a:a+s,b:b+s]; k,v=L.kind(m,f); t=[L.way(m,F[q],f) for q in('on','cure')]
                if k in(*L.GOOD,'not explained') and any(abs(q-1)>L.THERE or lo<L.HALF for q,lo in t): k='a switch is not in it'
                got.setdefault((what,s),[]).append(k not in L.GOOD)
    print(n,len(lit),{k:f'{sum(v)} of {len(v)}' for k,v in got.items()},flush=True)
