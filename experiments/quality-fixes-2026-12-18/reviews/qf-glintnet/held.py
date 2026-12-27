"""The reviewer's own measure of the net: a pattern of neighbouring sites that NO plane of the stack holds.
For each colour the three differences of a 2x2 quad (columns, rows, checker), less what the slope of the quad means gives, averaged over 8x8 quads (16 px).
A net = that average lies outside the range of the same average over ALL planes, by over 3 sigma of a plane's own noise and over T % of the local light.
It cannot call real fine texture a net while a plane holds it; `control` tries: every sharp plane is asked against the OTHER planes.
   python held.py range <window>            the range over all planes, kept
   python held.py ask <window> <file.npy>...   shares of quads over T
   python held.py control <window>"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
import pathlib; sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-review-glintnet\scripts')
import numpy as np, cv2
R=pathlib.Path('G:/strehl-work/qf-review-glintnet'); S=pathlib.Path('G:/strehl-work/tb3-window/store3')
K={'a':'0d51e8906c6fe35784abf9c0','b':'scarab','c':'300be2a2eb35247acef07706','beetle':'beetle','dragonfly':'dragonfly'}
N=8; T=(.25,.5,1,2,4)
def opened(n):
    from bench import Window
    return Window(S/K[n],store=R/'store',turn=1).wide
def sites(a):
    """[9,h,w] smoothed differences, [3,h,w] smoothed light"""
    a=np.asarray(a,'f4'); p,q,r,s=(a[i::2,j::2] for i,j in ((0,0),(0,1),(1,0),(1,1)))
    m=.25*(p+q+r+s); e=np.pad(m,((1,1),(1,1),(0,0)),'edge')
    gx=.125*(e[1:-1,2:]-e[1:-1,:-2]); gy=.125*(e[2:,1:-1]-e[:-2,1:-1])
    d=[.25*(p-q+r-s)+gx,.25*(p+q-r-s)+gy,.25*(p-q-r+s)]
    box=lambda v:cv2.blur(v,(N,N))
    return np.concatenate([box(v) for v in d],-1).transpose(2,0,1),box(m).transpose(2,0,1)
def ranges(n):
    f=R/f'range-{n}.npz'
    if f.exists(): return dict(np.load(f))
    w=opened(n); hi=lo=None
    for k in range(len(w.frames)):
        d,_=sites(w.planes[k])
        if hi is None: hi=np.full((2,*d.shape),-np.inf,'f4'); lo=-hi; top=np.zeros((2,*d.shape),'u1')
        g=d>hi[0]; hi[1]=np.where(g,hi[0],np.maximum(hi[1],d)); top[0]=np.where(g,k,top[0]); hi[0]=np.where(g,d,hi[0])
        g=d<lo[0]; lo[1]=np.where(g,lo[0],np.minimum(lo[1],d)); top[1]=np.where(g,k,top[1]); lo[0]=np.where(g,d,lo[0])
        v=np.asarray(w.variance[k],'f4'); v=v[::2,::2] if v.shape[0]==2*d.shape[1] else v; nv=v if k==0 else np.minimum(nv,v)
    np.savez(f,hi=hi,lo=lo,top=top,var=nv); return ranges(n)
def quarters(a):
    """least and greatest of the four 4x4-quad averages in each 8x8 box, so that one edge or rim in the box is no pattern"""
    a=np.asarray(a,'f4'); p,q,r,s=(a[i::2,j::2] for i,j in ((0,0),(0,1),(1,0),(1,1))); m=.25*(p+q+r+s); e=np.pad(m,((1,1),(1,1),(0,0)),'edge')
    gx=.125*(e[1:-1,2:]-e[1:-1,:-2]); gy=.125*(e[2:,1:-1]-e[:-2,1:-1])
    d=np.concatenate([.25*(p-q+r-s)+gx,.25*(p+q-r-s)+gy,.25*(p-q-r+s)],-1); b=cv2.blur(d,(4,4)); h,w=b.shape[:2]
    f=lambda i,j:cv2.warpAffine(b.reshape(h,w,-1)[...,:],np.float32([[1,0,j],[0,1,i]]),(w,h),flags=cv2.INTER_NEAREST,borderMode=cv2.BORDER_REFLECT) if 0 else np.roll(b,(i,j),(0,1))
    z=np.stack([f(i,j) for i in (-2,2) for j in (-2,2)]); return z.min(0).transpose(2,0,1),z.max(0).transpose(2,0,1)
def mesh(a,r,hi=None,lo=None):
    """as `excess`, but the pattern must stand in all four quarters of the box"""
    _,L=sites(a); u,v=quarters(a); hi=r['hi'][0] if hi is None else hi; lo=r['lo'][0] if lo is None else lo
    s=3*np.sqrt(cv2.blur(r['var'],(N,N))*2/4)/N; e=np.maximum(np.maximum(u-np.maximum(hi,0),np.minimum(lo,0)-v)-s,0); return (100*e/np.maximum(np.concatenate([L,L,L]),30)).max(0)
def excess(a,r,hi=None,lo=None):
    """share of light [h,w] in % by which the worst of nine differences leaves the range"""
    d,L=sites(a); hi=r['hi'][0] if hi is None else hi; lo=r['lo'][0] if lo is None else lo
    s=3*np.sqrt(cv2.blur(r['var'],(N,N))*2/4)/N          # three sigma of the average, one plane; variance is of the mean of two greens
    e=np.maximum(np.maximum(d-hi,lo-d)-s,0); return (100*e/np.maximum(np.concatenate([L,L,L]),30)).max(0)
def say(what,e,m=None):
    e=e[16:-16,16:-16]; m=np.ones(e.shape,bool) if m is None else m[16:-16,16:-16]
    print('%-46s'%what,'  '.join('>%g%%: %6d (%.3f %%)'%(t,(e[m]>t).sum(),100*(e[m]>t).mean()) for t in T),flush=True)
if __name__=='__main__':
    if sys.argv[1].endswith('2'): sys.argv[1]=sys.argv[1][:-1]; excess=mesh
    how,n=sys.argv[1:3]; r=ranges(n)
    if how=='ask':
        for f in sys.argv[3:]:
            e=excess(np.load(f),r); say(pathlib.Path(f).name,e)
            l,c,st,mid=cv2.connectedComponentsWithStats((e>1).astype('u1')); o=st[1:,4].argsort()[::-1][:6]; w=opened(n); X,Y=w.where(0,0)
            print('    largest pieces over 1 %:','; '.join('%d,%d %d quads, peak %.1f %%'%(X+2*mid[q+1][0],Y+2*mid[q+1][1],st[q+1,4],e[c==q+1].max()) for q in o))
    if how=='control':
        w=opened(n); rng=np.random.default_rng(4); h,wd=r['var'].shape
        flat=np.full((h*2,wd*2,3),900,'f4'); z=dict(hi=np.zeros((2,9,h,wd),'f4'),lo=np.zeros((2,9,h,wd),'f4'),var=np.full((h,wd),200,'f4'))
        say('flat, nothing planted, noise 20 DN',excess(flat+20*rng.standard_normal(flat.shape).astype('f4'),z))
        y,x=np.mgrid[:2*h,:2*wd]; mesh=(1-2.*(x%2)).astype('f4')[...,None]; disc=(np.hypot((x%128)-64,(y%128)-64)<14)[...,None]
        for p in (.5,1,2,4): say('flat, columns of +-%g %% planted, 28 px'%p,excess(flat*(1+p/100*mesh*disc)+20*rng.standard_normal(flat.shape).astype('f4'),z),cv2.erode(disc[::2,::2,0].astype('u1'),np.ones((3,3)))>0)
        for k in range(10,len(w.frames),max(len(w.frames)//7,1)):
            hi=np.where(r['top'][0]==k,r['hi'][1],r['hi'][0]); lo=np.where(r['top'][1]==k,r['lo'][1],r['lo'][0])
            e=excess(w.planes[k],r,hi,lo); g=np.asarray(w.planes[k][...,1]); f=cv2.blur((g-cv2.GaussianBlur(g,(0,0),1.2))**2,(16,16))[::2,::2]/np.maximum(r['var'],1)
            say('plane %d against the others'%w.numbers[k],e); say('   its finest 2 % (hairs, dots, rims)'.replace('%','%%')%() if 0 else '   its finest 2 percent',e,f>np.percentile(f,98))
