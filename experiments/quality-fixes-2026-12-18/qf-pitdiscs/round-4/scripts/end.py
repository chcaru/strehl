"""Where and how the form acts: steps 4 to 6 of the page, from q3.py's levels.   WIN NP python end.py <arm> <new name>:<json> ...
  floor [lo, hi]   the best plane's factor: under lo today's level stays, from hi on the form's, between them a fade in the logarithm; lo = hi: the reviewed yes or no
  calm  number     green (mean of four sites, today, clamped) over which a glint is: near it (reach samples, soft) the 2 px site differences are the mean of all planes; 0: nowhere, -1: everywhere;  reach  samples each way
  shrink number    the smooth part of the 2 px differences, so many times, is taken away only as far as there is something of its sign to take it from
  gate, ev, worse  as before (null: that rule out);   light [lo, hi]   acts too where today's clamped green of 8 px is lighter than the open form's by lo to hi in the logarithm (20 DN added); null: no
  flat: the whole 2 px size is the mean near glints (must fail)"""
import sys, json, numpy as np, torch, replay as r, cure as c, q3
T=torch.from_numpy; G=r.G; D=q3.D; BASE=dict(floor=[1e-3,1e-3],calm=0,reach=9,gate=[6,12],ev=[2,8],worse=[.5,1],flat=False,shrink=0,passes=4,light=None,weighted=False,own=None)
class End:
    def __init__(s): s.w=r.window(); s.L0=torch.load(G/'out/levels-rule.pt'); s.mean=torch.load(G/'out/mean.pt'); s.raw=T(np.load(G/'out/raw-rule.npy')); s.size=[tuple(x.shape[1:]) for x in s.L0]; s.now=q3.now_of()[0]; s.o0=s.out(s.raw,None).clamp(min=2.)
    def out(s,raw,own):
        """How far a sum lies out of the planes' range, in noise spreads. own None: 1.8 + 0.4 v; 'ratio': times what the merge's own variance has over that at the plane of least (most) luma; 'flat': twice the merge's luma variance there, for all twelve sites."""
        if own is None: return c.outside(raw)
        lo,hi=(T(np.load(G/f'out/{n}.npy')) for n in ('lo','hi')); v=np.load(G/'out/own-noise.npz'); f=lambda x: 1.8+.4*x.clamp(min=0); a,b=((f(lo)*T(v['rlo']),f(hi)*T(v['rhi'])) if own=='ratio' else (2*T(v['vlo'])[None],2*T(v['vhi'])[None])); return torch.maximum((lo-raw)/a.sqrt(),(raw-hi)/b.sqrt()).amax(0)
    def glint(s,a):
        if a['calm']<0: return torch.ones(s.size[0])
        h=(s.now>a['calm']).float()
        n=2*a['reach']+1; m=torch.nn.functional.max_pool2d(h[None,None],n,1,a['reach'])[0]; return r.smooth(r.smooth(m))[0]
    def levels(s,new,m,a):
        L=[x.clone() for x in c.mix(s.L0,new,m)]
        for k in range(1,8): L[k][D]=s.mean[k][D]
        g=L[0][D]-s.mean[0][D]
        x=g
        for _ in range(a['passes']): g=r.smooth(g)
        if a['shrink']: g=torch.where(g*x>0,torch.sign(x)*torch.minimum((a['shrink']*g).abs(),x.abs()),torch.zeros(()))    # the smooth part may only be taken away from what is there, never laid beside it
        L[0][D]=L[0][D]-g
        if a['calm']:
            q=s.glint(a); ch=list(range(12)) if a['flat'] else D; L[0][ch]=L[0][ch]+q*(s.mean[0][ch]-L[0][ch])
        return L
    def noise(s,z,a,m):
        """The drawn noise through the same steps, every choice held as the light made it: line 6. -> n6-<arm>.npy"""
        lo,hi=a['floor']; ns=torch.load(G/'out/noise-today.pt'); us=torch.load(G/'out/noise-mean.pt'); o=[]; L=[x.clone() for x in c.mix(s.L0,s.new,m)]; x=L[0][D]-s.mean[0][D]; g=x
        for _ in range(a['passes']): g=r.smooth(g)
        whole=(g*x>0)&((a['shrink']*g).abs()>=x.abs()); part=(g*x>0)&~whole
        for e in (0,1):
            fx=[ns[e][k]+t*(y-ns[e][k]) for k,(t,y) in enumerate(zip(s.t,z['noise'][e]))]; Q=[y.clone() for y in c.mix(ns[e],fx,m)]
            for k in range(1,8): Q[k][D]=us[e][k][D]
            d=Q[0][D]-us[e][0][D]; h=d
            for _ in range(a['passes']): h=r.smooth(h)
            d=d-h if not a['shrink'] else torch.where(whole,torch.zeros(()),torch.where(part,d-a['shrink']*h,d)); Q[0][D]=us[e][0][D]+d; o.append(r.upright(s.w,r.unlift(r.collapse(Q)).numpy())[...,1])
            if e==0 and not (G/'n6-today.npy').exists(): np.save(G/'n6-today.npy',np.stack([r.upright(s.w,r.unlift(r.collapse(ns[i])).numpy())[...,1] for i in (0,1)]).astype('f4'))
        return np.stack(o).astype('f4')
    def make(s,z,a):
        lo,hi=a['floor']; new=[]; s.t=[]
        for k,(x,b) in enumerate(zip(z['new'],z['bestw'] if a['weighted'] else z['best'])):
            t=(b>=hi).float() if lo==hi else (torch.log(b.clamp(min=1e-38)/lo)/np.log(hi/lo)).clamp(0,1); s.t.append(t); t=(b>=hi).float() if lo==hi else (torch.log(b.clamp(min=1e-38)/lo)/np.log(hi/lo)).clamp(0,1); new.append(s.L0[k]+t*(x-s.L0[k]) if lo!=hi else torch.where(b>=hi,x,s.L0[k]))
        s.new=new; o0=s.out(s.raw,a['own']); m=((o0-a['gate'][0])/(a['gate'][1]-a['gate'][0])).clamp(0,1) if a['gate'] else None; m=torch.ones(s.size[0]) if m is None else r.smooth(r.smooth(torch.nn.functional.max_pool2d(m[None,None],9,1,4)[0]))[0]; o0=o0.clamp(min=2.)
        if a['ev']: lo,hi=a['ev']; m=m*c.up_to((torch.log(T(np.load(G/'out/M2.npy'))/lo)/np.log(hi/lo)).clamp(0,1),s.size,2,0)
        if a['light']:
            lo,hi=a['light']; t=c.up_to((torch.log(T(np.load(G/'out/M2.npy'))/a['ev'][0])/np.log(a['ev'][1]/a['ev'][0])).clamp(0,1),s.size,2,0); img=c.finish(s.levels(new,t,a))[1]; form=r.gauss(r.lift(img),4)[2][q3.GREEN].clamp(min=0); old=q3.now_of()[2]
            u=((torch.log((old+20)/(form+20))-lo)/(hi-lo)).clamp(0,1); u=r.smooth(torch.nn.functional.max_pool2d(u[None,None],3,1,1)[0])[0]; m=torch.maximum(m,t*c.up_to(u,s.size,2,0).clamp(0,1))
        if a['worse']:
            lo,hi=a['worse']; o1=s.out(c.finish(s.levels(new,m,a))[0],a['own']); x=((o1/o0-lo)/(hi-lo)).clamp(0,1)*((o1-2)/2).clamp(0,1); m=m*(1-r.smooth(x[None])[0])
        L=s.levels(new,m,a); raw,img=c.finish(L); return m,L,raw,img
FINAL=BASE|dict(floor=[1e-12,1e-3],shrink=2,passes=1,weighted=True,own='ratio')       # the form of round 4
if __name__=='__main__':
    e=End(); z=torch.load(G/f'out/s-{sys.argv[1]}.pt')
    for x in sys.argv[2:]:
        n,_,j=x.partition(':'); m,L,raw,img=e.make(z,(FINAL if n!='old' else BASE)|json.loads(j or '{}')); np.save(G/f'out/v-{n}.npy',r.upright(e.w,img.numpy())); np.save(G/f'out/m-{n}.npy',m.numpy()); z.get('noise') and np.save(G/f'n6-{n}.npy',e.noise(z,(FINAL if n!='old' else BASE)|json.loads(j or '{}'),m)); print(n,'acts on %.3f of the sites, wholly on %.3f'%((m>0).float().mean(),(m>=.99).float().mean()),flush=True)
