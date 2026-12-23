"""seamr.py: the reviewer's own seam measures. A = today, B = the rule everywhere, J = a joined picture.
STEP: at outlines moved from -W to +48 px, arcs of 32 px, inside minus outside mean of log light over s px; what J has beyond the larger of A's and B's
own step there (0 for A and for B by construction). OUT: J (blurred 2 px) outside the range of A and B, share of light. Both on log(green + 8 DN)."""
import numpy as np, sys, cv2
from scipy.ndimage import gaussian_filter as G
from jobs import D,S
g=[4,1,2,11]
def load(tag,name,w,h): return np.fromfile(S/'out'/f'{tag}-{name}.f32',np.float32).reshape(12,h,w)
def LL(a): return np.log(np.maximum(a[g].mean(0),0)+8)
def arcs(L,q,at,s,seg=32):
    x0,y0,w,h=q; x0-=at; y0-=at; x1,y1=x0+w+2*at,y0+h+2*at; o=[]
    ys,xs=slice(y0+16,y1-16),slice(x0+16,x1-16)
    o.append(L[ys,x0:x0+s].mean(1)-L[ys,x0-s:x0].mean(1)); o.append(L[ys,x1-s:x1].mean(1)-L[ys,x1:x1+s].mean(1))
    o.append(L[y0:y0+s,xs].mean(0)-L[y0-s:y0,xs].mean(0)); o.append(L[y1-s:y1,xs].mean(0)-L[y1:y1+s,xs].mean(0))
    return np.concatenate([v[:len(v)//seg*seg].reshape(-1,seg).mean(1) for v in o])
def step(LA,LB,LJ,q,deep):
    o=[]
    for s in (2,8,32):
        best=(0,0,0)
        for at in range(-deep,49,4):
            e=np.maximum(np.abs(arcs(LJ,q,at,s))-np.maximum(np.abs(arcs(LA,q,at,s)),np.abs(arcs(LB,q,at,s))),0)
            r=np.sqrt((e**2).mean())
            if r>best[0]: best=(r,at,e.max())
        o.append('%2dpx %5.2f%% at %+4d (worst arc %5.1f%%)'%(s,100*best[0],best[1],100*best[2]))
    return ' | '.join(o)
def out(LA,LB,LJ,q):
    a,b,j=(G(v,2) for v in (LA,LB,LJ)); x0,y0,w,h=q; m=np.zeros(a.shape,bool); m[max(y0-256,0):y0+h+256,max(x0-256,0):x0+w+256]=1
    v=np.maximum(np.maximum(np.minimum(a,b)-j,j-np.maximum(a,b)),0)[m]; return 'outside A..B: >1%% %.2f%% of px, >5%% %.2f%%, worst %.0f%%'%(100*(v>.01).mean(),100*(v>.05).mean(),100*v.max())
def sq(q,f,W,H):
    y,x=np.mgrid[:H,:W]+.5; d=np.minimum(np.minimum(x-q[0],q[0]+q[2]-x),np.minimum(y-q[1],q[1]+q[3]-y))
    if f<=0: return (d>0).astype(np.float32)
    t=np.clip(d/f,0,1); return (t*t*(3-2*t)).astype(np.float32)
def bands(A,B,m,n=7):
    gm=[m]
    for _ in range(n): gm.append(cv2.pyrDown(gm[-1]))
    o=[]
    for a,b in zip(A,B):
        d=b-a; p=[]
        for _ in range(n):
            lo=cv2.pyrDown(d); p.append(d-cv2.pyrUp(lo,dstsize=d.shape[::-1])); d=lo
        r=d*gm[n]
        for k in range(n-1,-1,-1): r=cv2.pyrUp(r,dstsize=p[k].shape[::-1])+p[k]*gm[k]
        o.append(a+r)
    return np.stack(o)
def fixture(tag,base,rule,q,W,H,fades=(0,32,64,128)):
    A=load(base,'none',W,H); B=load(tag,rule+'-all',W,H); LA,LB=LL(A),LL(B); deep=min(q[2]//2-40,120)
    ch=np.abs(G(LB-LA,4)); x0,y0,w,h=q
    print(f'\n== {tag} {rule} {q}: light at the median {np.median(A[g].mean(0)[y0:y0+h,x0:x0+w]):.0f} DN; change of B against A inside {100*ch[y0:y0+h,x0:x0+w].mean():.0f} % at the mean; on the outline {100*np.mean([ch[y0,x0:x0+w].mean(),ch[y0+h,x0:x0+w].mean(),ch[y0:y0+h,x0].mean(),ch[y0:y0+h,x0+w].mean()]):.0f} %')
    def say(n,J): LJ=LL(J); print('%-26s'%n,step(LA,LB,LJ,q,deep),'|',out(LA,LB,LJ,q),flush=True)
    say('MADE 2 % square on A',A*(1+.02*sq(q,0,W,H))); say('MADE 2 % square on B',B*(1+.02*sq(q,0,W,H)))
    r=sq(q,0,W,H); r=np.maximum(G(r,12)-r*1.0,0)*.2; say('MADE soft ring 10 %',A*(1+r))
    print('  today and B themselves: ',step(LA,LB,LA,q,deep)[:34],out(LA,LB,LA,q))
    for f in fades: say(f'results faded, {f}',A+sq(q,f,W,H)*(B-A))
    say('results joined by band',bands(A,B,sq(q,0,W,H)))
    import glob,os
    for p in sorted(glob.glob(str(S/'out'/f'{tag}-{rule}-*.f32'))):
        n=os.path.basename(p)[len(tag)+len(rule)+2:-4]
        if n!='all': say('rule faded, '+n,load(tag,rule+'-'+n,W,H))
if __name__=='__main__':
    q=(512,512,384,384)
    if (S/'out/B-d-none.f32').exists():
        for r in ('cf2','cf7'): fixture('B-d','B-d',r,q,1408,1408)
        for r in ('dk7','out7'): fixture('B-d2','B-d',r,q,1408,1408)
    q=(704,128,256,256)
    if (S/'out/B-j0-none.f32').exists():
        for r in ('dk7','cf7'): fixture('B-j0','B-j0',r,q,1280,1376)
        for r in ('out7','far7'): fixture('B-j0b','B-j0',r,q,1280,1376)
