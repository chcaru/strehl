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
def grain(a): f=b.fine(np.ascontiguousarray(a[...,1].astype(np.float32))); return f
BOX={(3950,3940):(142,3942,3928,18,22),(4484,5320):(124,4485,5301,15,22),(4371,4937):(131,4362,4926,20,18),(4290,4640):(134,4305,4639,10,10),(4500,4720):(126,4471,4720,24,31)}
if len(sys.argv)>3: BOX=eval(sys.argv[3])
o0=c.outside(e.raw); mg=c.mask(e.raw,6,12); ev=c.up_to((torch.log(T(np.load(G/'out/M2.npy'))/2)/np.log(4)).clamp(0,1),e.size,2,0); m2=mg*ev; mf=R['round 4'][0]; names=list(R); near=lambda x,k: big(torch.nn.functional.interpolate(x[None,None],scale_factor=2**k,mode='nearest')[0,0][:e.size[0][0],:e.size[0][1]])
bb=[near(x,k) for k,x in enumerate(z['best'])]; Bb=[near(x,k) for k,x in enumerate(B)]; share=lambda x: np.clip(np.log(np.maximum(x,1e-38)/1e-12)/np.log(1e9),0,1); FG={n:grain(R[n][2]) for n in names}|{'today':grain(A)}; M=torch.from_numpy; GG=[near(T(np.load(G/f'out/M{k}.npy')),k) for k in (2,3,4)]
def like(f,q,s):
    o=(-9,0)
    for i in (-1,0,1):
        for j in (-1,0,1): u=f[s[0].start+i:s[0].stop+i,s[1].start+j:s[1].stop+j][KP]; v=q[s][KP]; cc=np.corrcoef(u,v)[0,1]; o=max(o,(cc,u.std()/v.std()))
    return o
for (x,y),(k,x0,y0,wd,hg) in BOX.items():
    s=np.s_[y0-Y:y0-Y+hg,x0-X:x0-X+wd]; Q={d:grain(np.asarray(w.planes[k+d]).astype('f4')) for d in (-1,0,1)}; p=np.asarray(w.planes[k])[...,1]; KP=(b.Gs(np.ascontiguousarray(p.astype('f4')),1)[s]<1.6*np.median(p[s]))&(np.abs(Q[0][s])<.5*max(np.median(p[s]),20)); globals().update(KP=KP); v=lambda a: float(np.median(a[s])); nz=np.random.default_rng(1).standard_normal((300,300)).astype('f4')*np.sqrt(1.8+.4*max(v(p),0)); ns=b.fine(nz).std()
    print('\n(%d%% of the box, its bright px left out)'%(100*KP.mean()),'%d,%d plane %d, box %d,%d %d x %d: light sharp %.0f, today %.0f, reviewed %.0f, round 4 %.0f DN | grain of the sharp plane %.1f DN, of noise alone %.1f; shared with the planes beside it %.2f, %.2f'%(x,y,k,x0,y0,wd,hg,v(p),v(A[...,1]),v(R['reviewed'][2][...,1]),v(R['round 4'][2][...,1]),Q[0][s][KP].std(),ns,like(Q[-1],Q[0],s)[0],like(Q[1],Q[0],s)[0]))
    print('   out of range %.1f; range rule %.2f, evidence at 8 px %.1f -> %.2f, today-stays %.2f, mask in all %.2f | floor: best plane, log10 at 2 4 8 16 px %s, let in by round 4 %s | averaging gate %s'%(v(big(o0)),v(big(mg)),v(GG[0]),v(big(ev)),np.median(big(mf)[s]/np.maximum(big(m2)[s],1e-6)),v(big(mf)),['%.1f'%np.log10(max(v(a),1e-38)) for a in bb],['%.2f'%v(share(a)) for a in bb],['%.2f'%v(a) for a in Bb]))
    print('   strength/likeness:',' | '.join('%s %.2f/%.2f'%(n,*like(FG[n],Q[0],s)[::-1]) for n in ['today','reviewed','round 4']+names[2:] if n not in ()))
for i,n in enumerate(names): np.save(G/f'out/v-five{i}.npy',R[n][2].astype('f4'))
crops.sheet([(x,y,[k]) for (x,y),k in list(K.items())[:5]] if 0 else [(x,max(y,Y+32),[k]) for (x,y),k in list(K.items())[:5]],sys.argv[2],('my-rule','v-five1','v-five0','v-five2','v-five5','v-five6','v-five8'),h=32,big=3)
