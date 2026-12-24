"""The key's own share in the crop (1 - keyed light / kept light), and how much of its shape each gain carries: correlation of gain with
the share after the light's own part is taken out (cubic in log light); W, the fault, is the control that must show it."""
import numpy as np, tifffile
exec(open('cond1.py').read().split("for k in ('jav'")[0])
N,K,G,T,U=(s(lin(n)) for n in ('n-dfly-none','n-dfly-keep','n-dfly-keep-r','t2-dfly-keep-r','n-dfly-unkeyed-r')); a=whole('dfly-keep')
x,y,n=7928,1152,400; c=np.s_[y:y+n,x:x+n]; m=np.clip(1-N/np.maximum(K,1e-9),0,1); print('share in the crop p5 p50 p95',np.percentile(m[c],[5,50,95]).round(3))
def part(q):
    l=np.log2(np.maximum(K[q],1e-9)); l=(l-l.mean())/l.std(); A=np.stack([l**i for i in range(6)],1); r=lambda v:v-A@np.linalg.lstsq(A,v,rcond=None)[0]; M=r(m[q])
    for nme,v in (('W keyed',G),('T areas',T),('U key off',U)):
        g=r(ev(v[q],K[q])); print('   %-9s correlation %+.3f, slope %+.3f stop per whole share'%(nme,np.corrcoef(g,M)[0,1],(g*M).sum()/(M*M).sum()))
q=np.zeros_like(a); q[c]=1; q&=a&(K<.02); print('crop',q.sum()); part(q)
r=np.zeros_like(a); r[::5,::5]=1; r&=a&(K<.02); print('whole area, each 5th px',r.sum()); part(r)
im=Image.open('pic/cond1.png'); dr=ImageDraw.Draw(im); dr.rectangle([0,425,405,446],fill=(40,40,40)); dr.text((4,428),"The key's share today (white = taken whole)",(230,230,230),font=ImageFont.load_default(13))
im.paste(Image.fromarray((m[c]*255).astype(np.uint8)).convert('RGB'),(0,447)); im.save('pic/cond1.png')
