"""Green of nine blocks along the lower outline of r2: arms, eight planes, the least of all planes and the texture plane."""
import sys; sys.path.insert(0,'.')
import numpy as np, blocks as B, fold as F
R=B.Rect(2); x0,y0,w,h=F.RECTS[2]; pas=F.last()[0]
P=[(8192,4064),(8224,4064),(8192,4096),(8160,4128),(8064,4192),(8096,4192),(8000,4224),(7712,4288),(7488,4384)]
def cut(m,x,y): a,b=x//2-x0,y//2-y0; return float(np.mean([m[i][b:b+16,a:a+16].mean() for i in F.SLOTS['g']]))
N='C:/strehl-scratch/impl/qf-haze/arms/r2-%s.f32'
arms={n:np.memmap(N%n,np.float32,'r',shape=(12,h,w)) for n in ('default','u-k16-07','s-k24','pt3')}
pl=[np.memmap(F.D/('p%d-f%03d-r2.f32'%(pas,j)),np.float32,'r',shape=(13,h,w)) for j in range(107)]
print('green DN by block: arms; planes 10 30 50 60 70 80 90 100; least over planes; texture plane of the hunt')
for x,y in P:
    v=[cut(m,x,y) for m in pl]; i=(y//2-y0)//16,(x//2-x0)//16
    print(x,y,' '.join('%s %.1f'%(n,cut(m,x,y)) for n,m in arms.items()),'|',' '.join('%.1f'%v[j] for j in (10,30,50,60,70,80,90,100)),'| least %.1f (plane %d) | k %d %.1f'%(min(v),int(np.argmin(v)),R.k[i],v[R.k[i]]))
