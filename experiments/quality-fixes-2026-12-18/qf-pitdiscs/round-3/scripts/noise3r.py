"""N1 for a round 2 form: noise of the window's own variance with the weights held, through today's merge and through the form (the reviewer's noise1.py and judge1.py, its numbers; only the form's weights are other).
WIN=.. NP=.. python noise2r.py <form> [<finished name>]: with a name, where it acts is taken from fin.py's m-<name>.npy, and nobody-let-in from dead-<form>.pt"""
import sys, numpy as np, torch, cv2, replay as r, cure as c, forms as F, light as l
T=torch.from_numpy; n=sys.argv[1]; fin=sys.argv[2] if len(sys.argv)>2 else None; s=F.Run([n]); a=F.arm(n); sizes=s.shape; raw=T(np.load(r.G/'out/raw-rule.npy')); m=T(np.load(r.G/f'out/m-{fin}.npy')) if fin else c.mask(raw,*a['gate']); dead=torch.load(r.G/f'out/dead-{n}.pt') if a['letin'] else None; B=[T(np.load(r.G/f'out/blend{k}.npy')) for k in range(8)]; nn=len(s.w.frames)
W4=np.stack([s.weigh(4,q) for q in range(nn)]).argmax(0); done=torch.load(r.G/f'out/{"pre" if fin else "levels"}-{n}.pt'); s.out[n]=done+s.L0[len(done):]
R={n:{j:s.picture(n,j) for j in range(1,6)}} if a['tol'] else {}
if a['ref']=='own': print('note: the reference is the kept levels of the form, gate and all')
SD=lambda p: torch.sqrt(1.8+.4*p.clamp(min=0)); keep=[]; D=[i for i in range(12) if i not in (0,4,5)]
for seed in range(2):
    num=None
    for q,(_n,p,*_x) in enumerate(r.frames(s.w)):
        e=torch.randn(p.shape,generator=torch.Generator().manual_seed(seed*1000+q))*SD(p); L,_g=r.lap(r.lift(e)); g=r.gauss(r.lift(p),4)
        if num is None: num,us,cn=[torch.zeros_like(x) for x in L],[torch.zeros_like(x) for x in L],[torch.zeros_like(x,dtype=torch.float64) for x in L[:4]]; den=[torch.zeros(x.shape[1:]) for x in L]; cd=[torch.zeros(x.shape[1:],dtype=torch.float64) for x in L[:4]]; one=torch.zeros_like(p)
        for k in range(8):
            v=T(np.array(s.weigh(k,q))); num[k]+=v*(L[k]/r.SCALE); us[k]+=L[k]/nn; den[k]+=v
            if k<a['fine']: f=v.double()*s.factor(n,q,k,R,g[k][l.GREEN]); cn[k]+=f*(L[k]/r.SCALE); cd[k]+=f
        near=T(np.kron(W4,np.ones((16,16),int))[:p.shape[1],:p.shape[2]]); one=torch.where(near==q,e,one)
    now=[torch.where(d>0,u+b*(x/d.clamp(min=1e-38)*r.SCALE-u),u) for x,u,d,b in zip(num,us,den,B)]
    fx=[torch.where(~(dead[k] if dead else ~(d>1e-30)),u+b*(torch.where(d>0,x/d.clamp(min=1e-300)*r.SCALE,u.double()).float()-u),t) for k,(x,d,u,b,t) in enumerate(zip(cn,cd,us,B,now))]
    out=[]
    for loud in (1,1.5):
        L=c.mix(now,[x*(loud if k<2 else 1) for k,x in enumerate(fx)],m); L=[x.clone() for x in L]
        if a['diff']:
            for k in range(a['diff'][0],8): L[k][D]=us[k][D]
            for k in range(a['diff'][0]):
                g=L[k][D]-us[k][D]
                for _ in range(a['diff'][2]): g=r.smooth(g)
                L[k][D]=L[k][D]-g
        out.append(r.unlift(r.collapse(L)))
    keep.append([r.upright(s.w,x.numpy())[...,1] for x in (r.unlift(r.collapse(now)),*out,one)]); print('seed',seed,flush=True)
N=np.stack(keep); today=np.load(r.G/'out/my-rule.npy')[...,1]; mm=np.load(r.G/'out/v-c2-mask.npy')>.5 if (r.G/'out/v-c2-mask.npy').exists() else np.zeros(today.shape,bool); rms=np.sqrt(np.stack([sum(cv2.GaussianBlur(N[z,i]**2,(0,0),4) for z in range(2))/2 for i in range(4)])); lit=np.zeros_like(mm); e=np.s_[684:-684,684:-684] if r.W=='dragonfly' else np.s_[300:-300,300:-300]; lit[e]=True; lit&=cv2.GaussianBlur(today,(0,0),6)>12
own=r.upright(s.w,r.unlift(m[None].expand(12,-1,-1).float().clone()).numpy())[...,1]>.5
dark=np.zeros_like(mm); dark[e]=True; dark&=cv2.GaussianBlur(today,(0,0),6)<=12; lo_=r.upright(s.w,np.load(r.G/'out/lo.npy'))[...,1]; fa=np.load(r.G/f'out/v-{fin or n}.npy')[...,1]; wt=lambda v,k: 100*(np.abs(v-lo_)<1e-3)[k].mean() if k.any() else 0
areas=[('lit skin where cure 2 acts',lit&mm),('all lit skin',lit),('DARK where cure 2 acts',dark&mm),('DARK where this form acts',dark&own),('all DARK',dark)]
if r.W=='beetle':
    import measure as M
    for p in ('P1','P2'): z=np.load(r.G/f'out/place-{p}.npz'); f=np.zeros_like(mm); f[M.at(M.BOX[p],0)]=z['m']; areas.append(('floor of '+p,f))
for word,i in ((n,1),('MUST FAIL: two finest sizes x 1.5',2)):
    q=rms[i]/np.maximum(rms[0],.05); one=rms[i]/np.maximum(rms[3],.05)
    for w,k in areas:
        if not k.any(): print(r.W,w,'none'); continue
        print('%s %s, %s (%d px): over today median %.3f, 95 %% %.2f | in DN median %.2f, today %.2f, one sharp plane %.2f | over one sharp plane by 2 %% in %.1f %% (today %.1f %%) | the clamp writes %.0f %% of them, today %.0f'%(r.W,word,w,k.sum(),*np.quantile(q[k],(.5,.95)),*[np.median(rms[z][k]) for z in (i,0,3)],100*(one[k]>1.02).mean(),100*(rms[0][k]/np.maximum(rms[3][k],.05)>1.02).mean(),wt(fa if i==1 else today*0-9,k),wt(today,k)))
