"""How much stronger is the fine winner than the best plane of the group that 32 px names? And does its light agree? On the hairs (they must be kept) and in the discs (they must not)."""
import json, sys, numpy as np, torch, replay as r, cure as c, light as l
T=torch.from_numpy; w=r.window(); X0,Y0=w.where(0,0); G=r.G; E=T(np.array(r.store('e4',None,'r'))); W=[r.store(f'w{k}',None,'r') for k in range(4)]; gs={k:r.store(f'g{k}',None,'r') for k in range(1,7)}; L0=torch.load(G/'out/levels-rule.pt')
up=lambda a: np.rot90(np.asarray(a),1)
sets={}
yy,xx=np.mgrid[:2592,:2592]
if r.W=='none':
    for x in json.load(open(r.HOME/'run/plant.json')):
        if x['kind']!='hair': continue
        i,j=x['floor']; u,v=(yy-i)*np.sin(x['angle'])+(xx-j)*np.cos(x['angle']),-(yy-i)*np.cos(x['angle'])+(xx-j)*np.sin(x['angle']); sets['hair %d wide %d nearer light %d at plane %d'%(x['wide'],x['nearer'],x['light'],x['plane']-x['nearer'])]=(np.abs(v)<x['wide']/2)&(np.abs(u)<50)
else:
    for p in ('P1','P2'):
        d=np.load(G/f'out/disc-{p}.npz'); b,m=d['box'],d['m']; f=np.zeros((2592,2592),bool); f[b[1]-Y0:b[3]-Y0,b[0]-X0:b[2]-X0]=m; sets[p]=f
sizes=[x.shape[1:] for x in W]
for k in (0,1,2):
    win=np.zeros(sizes[k],np.float32)-1; at=np.zeros(sizes[k],int); grp=np.zeros(sizes[k],np.float32); M=E.amax(0)
    for q in range(E.shape[0]):
        a=np.asarray(W[k][q]); m=a>win; win[m],at[m]=a[m],q; key=(E[q]/M.clamp(min=1e-9)); f=c.up_to(key,[*sizes,E.shape[1:]],4,k).numpy()>.5; grp=np.maximum(grp,np.where(f,a,0))
    ratio=(win/np.maximum(grp,1e-30))**(1/r.P[k]); R=r.expand(l.picture_of(L0,k+1),sizes[k])[0].numpy(); gw=np.zeros_like(win)
    for q in np.unique(at): g=r.expand(T(np.array(gs[k+1][q]))[None],sizes[k])[0].numpy(); m=at==q; gw[m]=g[m]
    dl=np.log((np.maximum(gw,0)+5)/(np.maximum(R,0)+5))
    for n,s in sets.items():
        m=up(np.zeros(sizes[k])).shape; ss=s[::2<<k,::2<<k][:m[0],:m[1]]; v=up(ratio)[ss]; d=up(dl)[ss]; print('%d px %-45s energy of winner over best of group: 10%% %.1f median %.1f 90%% %.1f | log light off: median %.2f, |.|: 50%% %.2f 90%% %.2f | winner planes %s'%(2<<k,n,*np.quantile(v,(.1,.5,.9)),np.median(d),*np.quantile(np.abs(d),(.5,.9)),np.round(np.quantile(up(at)[ss],(.1,.5,.9)))))
