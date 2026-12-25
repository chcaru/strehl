"""The made hairs beside and over the scarab's glints: contrast kept, hairs9.py's measure within 14 px along the hair.   WIN=glinthair python glinthair.py <v-name> ..."""
import json, sys, numpy as np, replay as r
from scipy import ndimage as nd
P=json.load(open(r.HOME/'run/glinthair.json')); w0=r.bench.Window(r.HOME/'store/scarab').wide; A=np.load(r.HOME/'run/scarab/out/my-rule.npy')[...,1]; hot=A>6000; lab,_=nd.label(hot,np.ones((3,3))); wide=nd.binary_dilation(hot,iterations=2); yy,xx=np.mgrid[-40:40,-40:40]; old={k:w0.planes[k][...,1] for k in {x['plane'] for x in P}}
def one(v,x,truth=False):
    i,j=x['floor']; s=np.s_[i-40:i+40,j-40:j+40]; u,c=yy*np.sin(x['angle'])+xx*np.cos(x['angle']),np.abs(-yy*np.cos(x['angle'])+xx*np.sin(x['angle'])); h=x['wide']/2
    if x['kind']=='beside': on=(c<max(h-.4,.6))&(np.abs(u)<14); near=(c>h+2)&(c<h+8)&(np.abs(u)<14)&~wide[s]
    else: g=lab[s]==x['glint']; on=(c<max(h-.4,.6))&g; near=(c>h+1.5)&(c<h+5)&g
    if truth: return x['light']-old[x['plane']][s][near].mean()
    return v[s][on].mean()-v[s][near].mean()
T=np.array([one(None,x,True) for x in P]); kept=lambda n: np.array([one(np.load(r.G/f'out/{n}.npy',mmap_mode='r')[...,1],x) for x in P])/T
def reach(n):
    """A second reading, thought of after the first figures were seen: how far the drawn hair moves the form's own picture towards the light that was drawn. 1: all the way."""
    a,b=(np.load(r.HOME/f'run/{q}/out/{n}.npy',mmap_mode='r')[...,1] for q in ('glinthair','scarab')); o=[]
    for x in P:
        i,j=x['floor']; s=np.s_[i-40:i+40,j-40:j+40]; u,c=yy*np.sin(x['angle'])+xx*np.cos(x['angle']),np.abs(-yy*np.cos(x['angle'])+xx*np.sin(x['angle'])); on=(c<max(x['wide']/2-.4,.6))&(np.abs(u)<(14 if x['kind']=='beside' else 40))
        if x['kind']=='over': on&=lab[s]==x['glint']
        e,f=a[s][on].astype(float),b[s][on].astype(float); o.append((e-f).mean()/(x['light']-f).mean())
    return np.array(o)
if __name__=='__main__':
    t=kept('my-rule'); b=np.array([x['kind']=='beside' for x in P]); d=t>=.5; print('beside: off, wide, nearer, light on ground:',[(x['off'],x['wide'],x['nearer'],round(x['light']),round(x['ground'])) for x in P if x['kind']=='beside']); print('over: wide, nearer, light on ground:',[(x['wide'],x['nearer'],round(x['light']),round(x['ground'])) for x in P if x['kind']=='over'])
    print('%-10s beside'%'today',np.round(t[b],2),'over',np.round(t[~b],2),'| held by today: %d of %d, %d of %d'%((d&b).sum(),b.sum(),(d&~b).sum(),(~b).sum()))
    for n in sys.argv[1:]:
        a=kept(n); q=a/t; f=lambda m: 'least %.2f %s'%(q[m&d].min(),'PASS' if q[m&d].min()>=.9 else 'FAIL') if (m&d).any() else 'none held'; print('%-10s beside'%n,np.round(a[b],2),f(b),'| over',np.round(a[~b],2),f(~b))
    print('second reading, how near to the drawn light:')
    for n in ['my-rule']+sys.argv[1:]:
        if (r.HOME/f'run/scarab/out/{n}.npy').exists(): a=reach(n); print('  %-10s beside'%n,np.round(a[b],2),'| over',np.round(a[~b],2))
