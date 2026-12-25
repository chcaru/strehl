"""The nine made hairs: contrast kept, the reviewer's measure (planted2.py, its lines, told as one table)."""
import json, sys, numpy as np, replay as r
P=json.load(open(r.HOME/'run/plant.json')); w0=r.bench.Window(r.HOME/'store/beetle').wide; yy,xx=np.mgrid[-100:100,-100:100]; H=[x for x in P if x['kind']=='hair']
def kept(v):
    o=[]
    for x in H:
        i,j=x['floor']; s=np.s_[i-100:i+100,j-100:j+100]; floor=w0.planes[x['plane']][...,1][s]; u,v_=yy*np.sin(x['angle'])+xx*np.cos(x['angle']),-yy*np.cos(x['angle'])+xx*np.sin(x['angle']); on=(np.abs(v_)<x['wide']/2-.4)&(np.abs(u)<50); near=(np.abs(v_)>x['wide']/2+2)&(np.abs(v_)<x['wide']/2+14)&(np.abs(u)<50); bg=floor[near].mean(); o.append((v[s][on].mean()-v[s][near].mean())/(x['light']-bg))
    return np.array(o)
t=kept(np.load(r.G/'out/my-rule.npy')[...,1]); print('today      ',np.round(t,2))
for n in sys.argv[1:]: a=kept(np.load(r.G/f'out/{n}.npy')[...,1]); print('%-11s'%n,np.round(a,2),'over today, least %.2f'%(a/t).min(),'PASS' if (a/t).min()>=.9 else 'FAIL')
