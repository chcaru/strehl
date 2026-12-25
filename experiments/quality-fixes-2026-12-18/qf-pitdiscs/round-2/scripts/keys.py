"""Held evidence, over the greatest there, of the plane that ought to win (hair: its own) or of the wrong fine winners (discs), at 8..64 px; and the misfit of light, signed."""
import json, numpy as np, torch, replay as r, cure as c, light as l
T=torch.from_numpy; w=r.window(); X0,Y0=w.where(0,0); G=r.G; up=lambda a: np.rot90(np.asarray(a),1); yy,xx=np.mgrid[:2592,:2592]; E={k:T(np.array(r.store(f'e{k}',None,'r'))) for k in (2,3,4,5)}; E={k:v/v.amax(0).clamp(min=1/16) for k,v in E.items()}; W1=r.store('w0',None,'r'); num={p:q for q,p in enumerate(w.numbers)}
sh=[(1296>>k)+((1296>>k)<<k<1296) for k in range(8)]; sizes=[(s,s) for s in [1296,648,324,162,81,41]]; gs={k:r.store(f'g{k}',None,'r') for k in range(1,6)}; L0=torch.load(G/'out/levels-rule.pt')
def tell(n,s,planes):
    ss=s[1::2,1::2]
    print(n, ' '.join('%d px %s'%(2<<k, '/'.join('%.2f'%np.median(up(c.up_to(E[k][planes].amax(0),sizes,k,0))[ss]) for _ in (0,))) for k in E), '| light off', ' '.join('%d px %+.2f'%(2<<k, np.median(np.log((up(c.up_to(T(np.array(gs[k][planes[len(planes)//2]])).clamp(min=0),sizes,k,0))[ss]+5)/(up(c.up_to(l.picture_of(L0,k)[0].clamp(min=0),sizes,k,0))[ss]+5)))) for k in gs))
if r.W=='planted':
    for x in json.load(open(r.HOME/'run/plant.json')):
        if x['kind']!='hair': continue
        i,j=x['floor']; u,v=(yy-i)*np.sin(x['angle'])+(xx-j)*np.cos(x['angle']),-(yy-i)*np.cos(x['angle'])+(xx-j)*np.sin(x['angle']); tell('hair %d wide %2d nearer light %3d'%(x['wide'],x['nearer'],x['light']),(np.abs(v)<x['wide']/2)&(np.abs(u)<50),[x['plane']-x['nearer']])
else:
    for p,ks in (('P1',[45,46,47]),('P1',[55,57,59]),('P1',[63,65,67]),('P1',[84]),('P2',[79,81]),('P2',[83,84]),('P2',[86,87]),('P2',[88,89]),('P2',[95])):
        d=np.load(G/f'out/disc-{p}.npz'); b,m=d['box'],d['m']; f=np.zeros((2592,2592),bool); f[b[1]-Y0:b[3]-Y0,b[0]-X0:b[2]-X0]=m; tell(p+str(ks),f,ks)
