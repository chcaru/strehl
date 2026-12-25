"""Noise of the window's own variance, weights held, sent through today's merge, the forms Y0 (as Q1) and Y3 (as Q3), and cure 2; before the clamp. Kept, not told: line6.py tells.
WIN NP python noise6.py [no-c2]    -> n6-<arm>.npy [seed, i, j], green, upright: today, one, Q1, Q3, loud (Q1, two finest sizes x 1.5), c2"""
import sys, numpy as np, torch, replay as r, cure as c, forms as F, light as l, cures as u
T=torch.from_numpy; s=F.Run(['Y0','Y3']); a={n:F.arm(n) for n in s.names}; nn=len(s.w.frames); sizes=s.shape; WC='no-c2' not in sys.argv; raw=T(np.load(r.G/'out/raw-rule.npy')); m={'Y0':T(np.load(r.G/'out/m-Q1.npy')),'Y3':T(np.load(r.G/'out/m-Q3.npy'))}; dead={n:torch.load(r.G/f'out/dead-{n}.pt') for n in s.names}; B=[T(np.load(r.G/f'out/blend{k}.npy')) for k in range(8)]; R={}
for n in s.names: done=torch.load(r.G/f'out/pre-{n}.pt'); s.out[n]=done+s.L0[len(done):]; R[n]={j:s.picture(n,j) for j in range(1,6)}
W4=np.stack([s.weigh(4,q) for q in range(nn)]).argmax(0); D=[i for i in range(12) if i not in (0,4,5)]; SD=lambda p: torch.sqrt(1.8+.4*p.clamp(min=0)); z=lambda x,d=torch.float32: torch.zeros(x.shape,dtype=d); keep={}
if WC: aa=u.arm('c2'); g2=u.groups(s.weigh,['c2'])['c2']; W=[r.store(f'w{k}',None,'r') for k in range(8)]; top=u.tops(g2,aa,W,sizes,nn); mc=c.mask(raw,4,8)
for seed in range(2):
    num=None
    for q,(_n,p,*_x) in enumerate(r.frames(s.w)):
        e=torch.randn(p.shape,generator=torch.Generator().manual_seed(seed*1000+q))*SD(p); L,_g=r.lap(r.lift(e)); g=r.gauss(r.lift(p),4)
        if num is None: num,us=[z(x) for x in L],[z(x) for x in L]; den=[z(x[0]) for x in L]; cn={n:[z(x,torch.float64) for x in L[:4]] for n in s.names}; cd={n:[z(x[0],torch.float64) for x in L[:4]] for n in s.names}; c2n,c2d=[z(x) for x in L[:4]],[z(x[0]) for x in L[:4]]; one=z(p)
        for k in range(8):
            v=T(np.array(s.weigh(k,q))); num[k]+=v*(L[k]/r.SCALE); us[k]+=L[k]/nn; den[k]+=v
            if k<4:
                for n in s.names: f=v.double()*s.factor(n,q,k,R,g[k][l.GREEN]); cn[n][k]+=f*(L[k]/r.SCALE); cd[n][k]+=f
                if WC and float(g2[q].max())>=1e-6: f=u.ww(g2,aa,W,sizes,top,k,q); c2n[k]+=f*L[k]; c2d[k]+=f
        near=T(np.kron(W4,np.ones((16,16),int))[:p.shape[1],:p.shape[2]]); one=torch.where(near==q,e,one)
    now=[torch.where(d>0,u_+b*(x/d.clamp(min=1e-38)*r.SCALE-u_),u_) for x,u_,d,b in zip(num,us,den,B)]; out={'today':now}
    for n,word in (('Y0','Q1'),('Y3','Q3')):
        fx=[torch.where(~dead[n][k],us[k]+B[k]*(torch.where(d>0,x/d.clamp(min=1e-300)*r.SCALE,us[k].double()).float()-us[k]),now[k]) for k,(x,d) in enumerate(zip(cn[n],cd[n]))]
        for w_,loud in ((word,1),('loud',1.5)):
            if n=='Y3' and loud>1: continue
            Lx=[x.clone() for x in c.mix(now,[x*(loud if k<2 else 1) for k,x in enumerate(fx)],m[n])]; q0,_,times=a[n]['diff']
            for k in range(q0,8): Lx[k][D]=us[k][D]
            for k in range(q0):
                g=Lx[k][D]-us[k][D]
                for _ in range(times): g=r.smooth(g)
                Lx[k][D]=Lx[k][D]-g
            out[w_]=Lx
    if WC: out['c2']=c.mix(now,[torch.where(d>1e-6,x/d.clamp(min=1e-30),t) for x,d,t in zip(c2n,c2d,now)],mc)
    for n,x in out.items(): keep.setdefault(n,[]).append(r.upright(s.w,r.unlift(r.collapse(x)).numpy())[...,1])
    keep.setdefault('one',[]).append(r.upright(s.w,one.numpy())[...,1]); print('seed',seed,flush=True)
for n,x in keep.items(): np.save(r.G/f'n6-{n}.npy',np.stack(x).astype(np.float32))
