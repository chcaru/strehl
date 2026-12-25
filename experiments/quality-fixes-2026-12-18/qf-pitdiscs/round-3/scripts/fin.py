"""The finish of a form alone, from its levels before the gate (out/pre-<form>.pt): where it acts. WIN NP python fin.py <form> <new name>:<json> ...
  gate [lo,hi]        as before, noise spreads out of the planes' range (today's sum)
  ev   [[size, lo, hi], ...]  act only where the greatest held evidence at that size is over lo, wholly from hi on (a ramp in the logarithm); the least of the sizes named
  veto [lo, hi, grow] where the form's own sum still lies so many spreads out of the range, today stays"""
import sys, json, numpy as np, torch, replay as r, cure as c
T=torch.from_numpy; G=r.G; L0=torch.load(G/'out/levels-rule.pt'); mu=torch.load(G/'out/means.pt')[:5]+torch.load(G/'out/means-high.pt'); raw=T(np.load(G/'out/raw-rule.npy')); size=[x.shape[1:] for x in L0]; w=r.window(); D=[i for i in range(12) if i not in (0,4,5)]
def ground_share(ev):
    t=torch.ones(size[0])
    for j,lo,hi in ev: t=torch.minimum(t,c.up_to((torch.log(T(np.load(G/f'out/M{j}.npy'))/lo)/np.log(hi/lo)).clamp(0,1),size,j,0))
    return t
def compose(pre,m,diff):
    L=[x.clone() for x in c.mix(L0,pre,m)]
    if diff:
        for k in range(diff[0],8): L[k][D]=mu[k][D]
        for k in range(diff[0]):
            g=L[k][D]-mu[k][D]
            for _ in range(diff[2]): g=r.smooth(g)
            L[k][D]=L[k][D]-g
    return L
def make(pre,a):
    m=c.mask(raw,*a.get('gate',(4,8)))
    if a.get('ev'): m=m*ground_share(a['ev'])
    L=compose(pre,m,a.get('diff',(1,'all',4))); rw,img=c.finish(L)
    for _ in range(a.get('times',1) if a.get('veto') else 0):
        lo,hi,grow=a['veto']; m=m*(1-c.mask(rw,lo,hi,grow)); L=compose(pre,m,a.get('diff',(1,'all',4))); rw,img=c.finish(L)
    if a.get('worse'):                                       # where the form leaves the sum as far out of the planes' range as today's was (from lo to hi of it), or farther, today stays
        lo,hi,grow=a['worse']; o0=c.outside(raw).clamp(min=2.); 
        for _ in range(a.get('times',1)):
            x=((c.outside(rw)/o0-lo)/(hi-lo)).clamp(0,1)*((c.outside(rw)-2)/2).clamp(0,1)
            if grow: x=torch.nn.functional.max_pool2d(x[None,None],2*grow+1,1,grow)[0,0]
            m=m*(1-r.smooth(x[None])[0]); L=compose(pre,m,a.get('diff',(1,'all',4))); rw,img=c.finish(L)
    return m,L,rw,img
if __name__=='__main__':
    pre=torch.load(G/f'out/pre-{sys.argv[1]}.pt')
    for x in sys.argv[2:]:
        n,_,j=x.partition(':'); m,L,rw,img=make(pre,json.loads(j or '{}')); np.save(G/f'out/v-{n}.npy',r.upright(w,img.numpy())); torch.save(L[:len(pre)],G/f'out/levels-{n}.pt'); np.save(G/f'out/m-{n}.npy',m.numpy()); print(n,'acts on %.3f of the sites, wholly on %.3f'%((m>0).float().mean(),(m>=.99).float().mean()),flush=True)
