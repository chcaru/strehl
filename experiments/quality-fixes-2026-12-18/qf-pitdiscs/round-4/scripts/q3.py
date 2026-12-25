"""The two-read form written again from its page (q3-spec.md), all four sizes in ONE read, several arms at once. Today's merge, weights and held evidence come from lane/replay.py.
WIN NP python q3.py <arm> ...     arms: 'Q' and what Q is not: Q,dead=.4   Q,bits=32
Kept: out/s-<arm>.pt  (new levels without any floor, best factor by size, both by size 0..3), out/mean.pt (the mean of all planes, sizes 0 to 7)."""
import sys, time, numpy as np, torch, replay as r
T=torch.from_numpy; G=r.G; M4=(0,4,5); D=[i for i in range(12) if i not in M4]; GREEN=4
BASE=dict(h02=.7,h12=.7,h13=.25,h23=.5,h34=.5,power=16,dead=.5,tol=.1,ped=20.,relief=.3,bits=64,shift=0)
def parse(x): n,*o=x.split(','); return x, BASE|{k:float(v) for k,v in (a.split('=') for a in o)}
def up(a,sizes,j,k):
    a=a[None]
    for i in range(j-1,k-1,-1): a=r.expand(a,sizes[i])
    return a[0].clamp(min=0)
def now_of(): return [g[GREEN].clamp(min=0) for g in r.gauss(r.lift(torch.minimum(torch.maximum(T(np.load(G/'out/raw-rule.npy')),T(np.load(G/'out/lo.npy'))),T(np.load(G/'out/hi.npy')))),5)]
KEYS={0:((2,'h02'),),1:((2,'h12'),(3,'h13')),2:((3,'h23'),),3:((4,'h34'),)}
class Q3:
    def __init__(s,w):
        s.w=w; s.n=len(w.frames); s.weigh=r.weights(True); s.now=now_of(); s.E={j:r.store(f'e{j}',None,'r') for j in (2,3,4)}; s.M={j:T(np.load(G/f'out/M{j}.npy')) for j in (2,3,4)}
        s.sizes=[tuple(x.shape) for x in s.now]; s.sizes=[tuple(np.load(G/f'out/w{k}.npy',mmap_mode='r').shape[1:]) for k in range(8)]
        f=G/'out/top4.pt'                                    # the greatest weight at a sample: only the quotient of two counts
        if not f.exists():
            t=[torch.zeros(z) for z in s.sizes[:4]]
            for q in range(s.n):
                for k in range(4): t[k]=torch.maximum(t[k],T(np.array(s.weigh(k,q))))
            torch.save(t,f)
        s.top=torch.load(f); s.coarse=[r.expand(s.now[k+1][None],s.sizes[k])[0] for k in (0,1)]
    def plane(s,q,g):
        """What a plane brings, for all arms: relative keys brought to each size, its own green mean."""
        s.key={}; s.own=[x[GREEN].clamp(min=0) for x in g[:6]]; s.q=q
    def factor(s,a,k):
        qq=int((s.q+a['shift'])%s.n); f=torch.ones(s.sizes[k])
        for j,h in KEYS[k]:
            if (qq,j,k) not in s.key: s.key[qq,j,k]=up(T(np.array(s.E[j][qq]))/s.M[j],s.sizes,j,k)
            f=f*(s.key[qq,j,k]/a[h]).clamp(max=1)**a['power']
        d=0
        for j in (k+1,k+2):
            if j>5: continue
            x=torch.log((s.own[j]+a['ped'])/(s.now[j]+a['ped'])); d=d+up(torch.where(x>0,((x-a['dead']).clamp(min=0)/a['tol'])**2,(x/100)**2),s.sizes,j,k)
        if k<2: dk=-torch.log((s.own[k]+a['ped'])/(s.coarse[k]+a['ped'])); d=d*(1-(dk/a['relief']).clamp(0,1))
        return f*torch.exp(-d.clamp(max=60))
def held_noise(w,s,seed):
    """What the reviewer's noise6.py draws: the window's own variance, the same seeds, weights held."""
    def draw(q,p): return torch.randn(p.shape,generator=torch.Generator().manual_seed(seed*1000+q))*torch.sqrt(1.8+.4*p.clamp(min=0))
    return draw
def run(names,noise=False):
    w=r.window(); s=Q3(w); arms=dict(parse(x) for x in names); B=[T(np.load(G/f'out/blend{k}.npy')) for k in range(4)]; mean=None; t0=time.time()
    ty={n:torch.float64 if a['bits']==64 else torch.float32 for n,a in arms.items()}; num={n:[torch.zeros(12,*z,dtype=ty[n]) for z in s.sizes[:4]] for n in arms}; den={n:[torch.zeros(z,dtype=ty[n]) for z in s.sizes[:4]] for n in arms}; best={n:[torch.zeros(z) for z in s.sizes[:4]] for n in arms}; bw={n:[torch.zeros(z) for z in s.sizes[:4]] for n in arms}
    S=(0,1) if noise else (); own=noise and not (G/'n6-one.npy').exists(); f32=lambda *z: torch.zeros(*z); nn={n:{e:[f32(12,*z) for z in s.sizes[:4]] for e in S} for n in arms}
    if S: us={e:[f32(12,*z) for z in s.sizes] for e in S}; W4=T(np.kron(np.stack([s.weigh(4,q) for q in range(s.n)]).argmax(0),np.ones((16,16),int)))
    if own: tn={e:[f32(12,*z) for z in s.sizes] for e in S}; td=[f32(*z) for z in s.sizes]; one={}
    for q,(_n,p,*_x) in enumerate(r.frames(w)):
        L,g=r.lap(r.lift(p)); s.plane(q,g); mean=[a.add_(b) for a,b in zip(mean,L)] if mean else [x.clone() for x in L]
        nz={e:held_noise(w,s,e)(q,p) for e in S}
        if own:
            for e in S: z=W4[:p.shape[1],:p.shape[2]]==q; one[e]=torch.where(z,nz[e],one[e] if e in one else torch.zeros(p.shape))
        nz={e:r.lap(r.lift(x))[0] for e,x in nz.items()}
        for e in S:
            for k in range(8): us[e][k]+=nz[e][k]/s.n
        if own:
            for k in range(8):
                v=T(np.array(s.weigh(k,q))); td[k]+=v
                for e in S: tn[e][k]+=v*(nz[e][k]/r.SCALE)
        for k in range(4):
            wt=T(np.array(s.weigh(k,q)))/s.top[k].clamp(min=1e-38)
            for n,a in arms.items(): f=s.factor(a,k); best[n][k]=torch.maximum(best[n][k],f); bw[n][k]=torch.maximum(bw[n][k],torch.where(wt>0,f,torch.zeros(()))); v=wt.to(ty[n])*f; num[n][k]+=v*L[k]; den[n][k]+=v; [nn[n][e][k].add_((v*nz[e][k]).float()) for e in S]
        if q%40==0: print('read',q,'%.0f s'%(time.time()-t0),flush=True)
    mean=[x/s.n for x in mean]; torch.save(mean,G/'out/mean.pt')
    if S: torch.save(us,G/'out/noise-mean.pt')
    if own: torch.save({e:[torch.where(d>0,u+(T(np.load(G/f'out/blend{k}.npy')))*(x/d.clamp(min=1e-38)*r.SCALE-u),u) for k,(x,d,u) in enumerate(zip(tn[e],td,us[e]))] for e in S},G/'out/noise-today.pt'); np.save(G/'n6-one.npy',np.stack([r.upright(w,one[e].numpy())[...,1] for e in S]).astype('f4'))
    for n in arms:
        new=[torch.where(d>0,(mean[k]+B[k]*(x/d.clamp(min=1e-300 if d.dtype==torch.float64 else 1e-38)-mean[k])).float(),mean[k]) for k,(x,d) in enumerate(zip(num[n],den[n]))]; nz=None if not S else {e:[torch.where(d>0,us[e][k]+B[k]*((x/d.clamp(min=1e-30)).float()-us[e][k]),us[e][k]) for k,(x,d) in enumerate(zip(nn[n][e],den[n]))] for e in S}; torch.save(dict(new=new,best=best[n],bestw=bw[n],noise=nz),G/f'out/s-{n}.pt'); print(n,'nobody has weight left at',['%.4f'%float((d<=0).float().mean()) for d in den[n]],flush=True)
if __name__=='__main__': run([a for a in sys.argv[1:] if a!='noise'],'noise' in sys.argv)
