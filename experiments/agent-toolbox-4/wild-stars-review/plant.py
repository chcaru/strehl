"""python plant.py ARM [ARM ...] : glints made with a lens known only to the key, laid into the scarab's real planes, then found, picked and fitted by lane W1's own find.py, pick.py and fit.py.
Arms and pass lines: passlines.txt T1, T2. The key is used for one thing: to tell a planted pick from a real one."""
import sys, os, io, contextlib, json, time, numpy as np, cv2
HERE=os.path.dirname(os.path.abspath(__file__)); CODE=HERE+'/../wild-stars/code'; G='G:/strehl-work/tb4-review-stars/'; sys.path[:0]=[CODE,HERE]; os.chdir(G+'tmp'); import maker as mk
FC,C=.79,.195; LENS=dict(coma_y=-.105,coma_x=-.010,tref_x=.013,sph=.036,sph2=.017)       # near the claim, not equal to it
NP=80; N,R=15,25
A0=np.load(G+'m/scarab-g.npy',mmap_mode='r'); K,H,W=A0.shape
def places(rng):
    top=np.load('G:/strehl-work/tb4-wild-stars/m/scarab-top.npy'); arg=np.load('G:/strehl-work/tb4-wild-stars/m/scarab-arg.npy'); far=cv2.distanceTransform((top<np.percentile(top,92)).astype(np.uint8),cv2.DIST_L2,5)
    c=np.argwhere((far>8)&(arg>N+2)&(arg<K-N-3)); rng.shuffle(c); pos=[]
    for y,x in c:
        if 40<y<H-40 and 40<x<W-40 and all(np.hypot(y-a,x-b)>58 for a,b,_ in pos): pos.append((int(y),int(x),int(arg[y,x])))
        if len(pos)==NP: break
    return pos
def make(arm,seed=5):
    rng=np.random.default_rng(seed); pos=places(rng); frac=rng.random((K,2)); out=[]; key=[]; an0=np.pi/2                    # shared direction: down the rows, where the claimed coma lies
    drift=np.zeros((K,2))
    if arm=='misplaced': drift=np.cumsum(rng.normal(0,.02,(K,2)),0); drift[:,0]+=.03*np.arange(K); drift+=rng.normal(0,.07,(K,2))
    for y,x,k in pos:
        a=rng.normal(0,.035,2); own=dict(astig0=a[0],astig45=a[1]); g=rng.normal(0,.65,2); gx,gy=g; fill,tail=None,None; lens={}
        if arm in('tilt','mirrorcubic','misplaced','tail','known','double'): fill=mk.tilt(gx,gy)
        if arm=='double': fill=mk.tilt(2*gx,2*gy)
        if arm=='sharedtilt': fill=mk.tilt(gx,gy+.65)
        if arm=='sharedtilt2': fill=mk.tilt(gx,gy+1.3)
        if arm=='edge': fill=mk.edge(rng.uniform(-.9,-.1),rng.uniform(0,2*np.pi))
        if arm=='sharededge': fill=mk.edge(rng.uniform(-.9,-.1),an0+rng.normal(0,.35))
        if arm=='patchy': fill=mk.patchy(rng,.65)
        if arm=='knownedge': fill=mk.edge(rng.uniform(-.9,-.1),an0+rng.normal(0,.35))
        if arm=='mirrorcubic': q=rng.normal(0,.05,4); own.update(coma_y=q[0],coma_x=q[1],tref_y=q[2]*.6,tref_x=q[3]*.6)
        if arm=='tail': tail=(.3,rng.uniform(1.,3.5),an0+rng.normal(0,.3))
        if arm.startswith('known'): lens=LENS
        p=dict(k=k,y=y,x=x,dy=rng.uniform(-.5,.5),dx=rng.uniform(-.5,.5),f=rng.uniform(-.8,.8),rad=rng.uniform(1.,2.4),flux=10**rng.uniform(4.9,6.3)); js=np.arange(-N-3,N+4); kk=np.clip(k+js,0,K-1)
        s=mk.star(js,FC,C,lens,fill,own,p['f'],(p['dy'],p['dx']),p['rad'],tail,off=drift[kk]-drift[k],frac=frac[kk])*p['flux']; s=s+rng.normal(size=s.shape)*np.sqrt(np.maximum(s,0)*.183*.65)
        out.append((k,y,x,s.astype(np.float32))); key.append(p)
    return out,key
class Laid:                                                          # the real planes with the made glints on them, read as W1's code reads its file
    def __init__(s,st): s.st=st; s.shape=A0.shape
    def full(s,k):
        p=np.array(A0[k])
        for c,y,x,q in s.st:
            i=k-c+N+3
            if 0<=i<len(q):
                y0,x0=y-32,x-32; a,b,c2,d=max(y0,0),min(y0+64,H),max(x0,0),min(x0+64,W); p[a:b,c2:d]+=q[i][a-y0:b-y0,c2-x0:d-x0]
        return p
    def __getitem__(s,i):
        if isinstance(i,(int,np.integer)): return s.full(int(i))
        k,ys,xs=i; one=not isinstance(k,slice); ks=[int(k)] if one else range(*k.indices(K)); o=np.array(A0[ks[0]:ks[-1]+1,ys,xs]); y0,x0=ys.start,xs.start; h,w=o.shape[1:]
        for c,y,x,q in s.st:
            a,b,c2,d=max(y-32,y0),min(y+32,y0+h),max(x-32,x0),min(x+32,x0+w)
            if a<b and c2<d:
                for n,kk in enumerate(ks):
                    j=kk-c+N+3
                    if 0<=j<len(q): o[n,a-y0:b-y0,c2-x0:d-x0]+=q[j][a-y+32:b-y+32,c2-x+32:d-x+32]
        return o[0] if one else o
class Zero:
    shape=A0.shape
    def __getitem__(s,i): k,ys,xs=i; n=(ys.stop-ys.start,xs.stop-xs.start); return np.zeros(((k.stop-k.start,)+n) if isinstance(k,slice) else n,np.float32)
def chain(laid,tag,quiet=True):
    """W1's find.py and pick.py, text unchanged, given these planes instead of its file"""
    real,mem=np.load,{}
    def load(f,**kw):
        f=str(f)
        if f.endswith('-g.npy'): return laid
        if f.endswith(('-b.npy','-r.npy')): return Zero()
        return mem[f] if f in mem else real(f,**kw)
    sv,svz,av,im=np.save,np.savez,sys.argv,cv2.imwrite; np.load=load; np.save=lambda f,a:mem.__setitem__(f,a); np.savez=lambda f,**k:mem.__setitem__(f,k); cv2.imwrite=lambda *a:True
    try:
        with contextlib.redirect_stdout(io.StringIO()) as o:
            for prog,args in (('find',['scarab','1.10']),('pick',['scarab','1.1','15','100000'])): sys.argv=[prog+'.py',*args]; exec(compile(open(f'{CODE}/{prog}.py').read(),prog,'exec'),{'__name__':'x'})
    finally: np.load,np.save,np.savez,sys.argv,cv2.imwrite=real,sv,svz,av,im
    return mem['../m/scarab-stars.npz'],mem['../m/scarab-cand.npy'],o.getvalue()
if __name__=='__main__':
    from chain import whole, report
    for arm in sys.argv[1:]:
        t=time.time()
        if arm=='check':                                              # nothing laid: W1's own list must come back
            z,c,_=chain(Laid([]),arm); w=np.load('G:/strehl-work/tb4-wild-stars/m/scarab-stars.npz'); print('check: candidates',c.shape,np.load('G:/strehl-work/tb4-wild-stars/m/scarab-cand.npy').shape,'first 80 picks equal',np.array_equal(z['o'][:80,:3],w['o'][:80,:3]),flush=True); continue
        st,key=make(arm); z,cand,_=chain(Laid(st),arm); o=z['o']; pos=np.array([(p['x'],p['y']) for p in key]); d=np.hypot(o[:,None,0]-pos[None,:,0],o[:,None,1]-pos[None,:,1]); hit=np.nonzero(d.min(1)<4)[0]; rank=hit
        n60=(hit<60).sum(); use=hit[:24]; P=z['P'][use,0]; oo=o[use]; field=np.stack([(oo[:,1]-H/2)/1000,(oo[:,0]-W/2)/1000],1); np.savez(G+f'm/plant-{arm}.npz',P=P,o=oo,key=np.array([key[i] for i in d[use].argmin(1)],dtype=object),field=field,N=N)
        print(f'{arm}: planted {len(key)}, among all {len(o)} picks {len(hit)}, among the first 60 picks {n60}; fitted {len(use)}; {time.time()-t:.0f} s',flush=True)
        js=np.arange(-N,N+1)[1::2]
        for g in (0,1,2): q,per,chi=whole(P[g::3,1::2],field[g::3],js,.78,.19); report(f'{arm} {g}',q,per,chi,.78,.19,G+f'm/fit-{arm}-{g}.pt')
