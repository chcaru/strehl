"""Why is it still flat? At given places: the px where the form keeps under half of the sharp plane's grain (green, detail of 2 to 8 px, over 4 px round), and the form again with ONE rule taken out at a time.
WIN=scarab NP=182 python five.py <arm file s-*.pt> <sheet file>"""
import sys, numpy as np, torch, replay as r, cure as c, end, blocks as b, twelve_pick as t, crops
K={(3950,3940):142,(4484,5320):124,(4371,4937):131,(4290,4640):134,(4500,4720):126,(4190,5240):138,(4276,4444):134}; F=end.BASE|dict(floor=[1e-12,1e-3],shrink=2,passes=1); T=torch.from_numpy; G=r.G
e=end.End(); z=torch.load(G/f'out/s-{sys.argv[1]}.pt'); B=[T(np.load(G/f'out/blend{k}.npy')) for k in range(4)]; w=e.w; X,Y=w.where(0,0); up=lambda v: r.upright(w,v.numpy())
def arm(z=z,m=None,**a):
    a=F|a; q=end.End.make
    if m is None: mm,L,raw,img=e.make(z,a)
    else: e.make(z,a); mm=m; raw,img=c.finish(e.levels(e.new,mm,a))
    return mm,raw,up(img)
free=dict(new=[torch.where(b_>1e-3,e.mean[k]+(x-e.mean[k])/b_.clamp(min=1e-3),x) for k,(x,b_) in enumerate(zip(z['new'],B))],best=z['best'])
one=torch.ones(e.size[0]); R={}
R['round 4']=arm(); R['reviewed']=arm(floor=[1e-3,1e-3],shrink=0,passes=4); R['no range rule']=arm(gate=[-9,-8]); R['no evidence rule']=arm(ev=None); R['no today-stays']=arm(worse=None); R['no floor']=arm(floor=[1e-37,1e-37]); R['no averaging gate']=arm(z=free); R['acts everywhere']=arm(m=one); R['everywhere, no floor, no averaging']=arm(z=free,m=one,floor=[1e-37,1e-37])
A=np.load(G/'out/my-rule.npy'); grid=lambda x,y: ((x-X)//2,e.size[0][1]-1-(y-Y)//2); big=lambda m: np.rot90(m.numpy(),1).repeat(2,0).repeat(2,1)
def grain(a): f=b.fine(np.ascontiguousarray(a[...,1].astype(np.float32))); return np.sqrt(b.Gs(f*f,4))
nz=np.random.default_rng(1).standard_normal((400,400)).astype('f4'); unit=float(np.median(np.sqrt(b.Gs(b.fine(nz)**2,4))))/1.0
o0=c.outside(e.raw); mg=c.mask(e.raw,6,12); ev=c.up_to((torch.log(T(np.load(G/'out/M2.npy'))/2)/np.log(4)).clamp(0,1),e.size,2,0); m2=mg*ev; mf=R['round 4'][0]; lo,hi=(up(T(np.load(G/f'out/{n}.npy')))[...,1] for n in ('lo','hi')); names=list(R); GR={n:grain(R[n][2]) for n in names}; GT=grain(A); raw1=up(R['round 4'][1])[...,1]
bb=[big(torch.maximum(x,torch.tensor(1e-38))) if k==0 else big(r.torch.nn.functional.interpolate(x[None,None],scale_factor=2**k,mode='nearest')[0,0][:e.size[0][0],:e.size[0][1]]) for k,x in enumerate(z['best'])]; Bb=[big(r.torch.nn.functional.interpolate(x[None,None],scale_factor=2**k,mode='nearest')[0,0][:e.size[0][0],:e.size[0][1]]) for k,x in enumerate(B)]
for (x,y),k in K.items():
    p=np.asarray(w.planes[k]).astype('f4'); gp=grain(p); s=np.s_[max(y-Y-32,0):y-Y+32,max(x-X-32,0):x-X+32]; noise=unit*np.sqrt(1.8+.4*np.maximum(b.Gs(np.ascontiguousarray(p[...,1]),4),0)); real=gp[s]>2*noise[s]; q=lambda n: GR[n][s]/gp[s]; flat=real&(q('reviewed')<.5); f4=real&(q('round 4')<.5); ft=real&(GT[s]/gp[s]<.5)
    print('\n%d,%d plane %d: real grain on %d px; flat today %d, reviewed form %d, round 4 %d%s'%(x,y,k,real.sum(),ft.sum(),flat.sum(),f4.sum(),'  (the crop is cut by the window: %s px)'%(gp[s].shape,) if gp[s].size<4096 else ''))
    if flat.sum()<12: continue
    v=lambda a: np.median(a[s][flat]); print('   on the flat px of the reviewed form, middle values: light today %.0f, sharp plane %.0f | out of range %.1f spreads; share by the range rule %.2f, evidence %.2f, today-stays %.2f, in all %.2f'%(v(A[...,1]),v(p[...,1]),v(big(o0)),v(big(mg)),v(big(ev)),np.median((big(mf)[s]/np.maximum(big(m2)[s],1e-6))[flat]),v(big(mf))))
    print('   best plane under 1/1000 at 2, 4, 8, 16 px: %s of them | averaging gate (1 chooses) at 2, 4, 8, 16 px: %s | the clamp writes %.0f %% of them'%(['%.2f'%(a[s][flat]<1e-3).mean() for a in bb],['%.2f'%v(a) for a in Bb],100*((raw1<lo)|(raw1>hi))[s][flat].mean()))
    print('   still flat with one rule out:',' | '.join('%s %d'%(n,(real&(q(n)<.5)).sum()) for n in names))
for i,n in enumerate(names): np.save(G/f'out/v-five{i}.npy',R[n][2].astype('f4'))
crops.sheet([(x,y,[k]) for (x,y),k in list(K.items())[:5]] if 0 else [(x,max(y,Y+32),[k]) for (x,y),k in list(K.items())[:5]],sys.argv[2],('my-rule','v-five1','v-five0','v-five2','v-five5','v-five6','v-five8'),h=32,big=3)
