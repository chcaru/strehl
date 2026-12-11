import json, sys, math
def analyse(path, label, on=None):
    t = json.load(open(path))
    gs = t['groups']
    sc = [(i, g['score'], g.get('sigma')) for i, g in enumerate(gs) if g.get('score') is not None]
    s = [x[1] for x in sc]
    def med(v):
        v = sorted(v); n = len(v); return v[n//2] if n % 2 else (v[n//2-1]+v[n//2])/2
    b = med(s); sp = 1.4826*med([abs(x-b) for x in s])
    print(f'{label}: n={len(s)} baseline={b:.4f} spread={sp:.4f} single={b+max(3*sp,0.05):.4f}')
    w=5; root=math.sqrt(w)
    best=None
    for k in range(len(s)-w+1):
        win=sc[k:k+w]; mean=sum(x[1] for x in win)/w
        sigs=[x[2] for x in win if x[2] is not None]
        sig=2*math.sqrt(sum(x*x for x in sigs)/len(sigs))/root if sigs else 0
        wl=b+max(3*sp/root,sig,0.05)
        m=mean-wl
        if best is None or m>best[0]: best=(m,k,mean,wl,[round(x[1],3) for x in win],[x[0]+1 for x in win])
    print(f'  best window margin {best[0]:+.4f} (mean {best[2]:.4f} vs limit {best[3]:.4f}) planes {best[5]} scores {best[4]}')
    if on is not None:
        off=[x for i,x,_ in sc if i < on]; run=[x for i,x,_ in sc if i >= on]
        rms=lambda v: math.sqrt(sum(x*x for x in v)/len(v))
        print(f'  off: n={len(off)} mean={sum(off)/len(off):.3f} rms={rms(off):.3f} median={med(off):.3f}; running: n={len(run)} mean={sum(run)/len(run):.3f} rms={rms(run):.3f} median={med(run):.3f}')
analyse('product-default.trace.json','p4a v1 product')
for a in sys.argv[1:]:
    p,l,o=a.split('|'); analyse(p,l,int(o) if o else None)
