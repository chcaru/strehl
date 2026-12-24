"""The two beetles: their points, slid, the grid between them, and the simplest rule"""
from slide import *; from known import stiff,outline,inside
PA,ix=trunk(CY); PB,_=trunk(SC); tw=twins(ix); fa,ga,La=frame(PA,ix,CY); fb,gb,Lb=frame(PB,ix,SC)
a,b0=fa(PA),fb(PB); b=slide(a,b0,ix,lines(SC,fb)); ea,da=even_sides(a,tw); eb,db=even_sides(b,tw)
NOISE=.0047; f,lam=stiff(a,b,NOISE); f0,_=stiff(a,b0,NOISE)
def rule(nw,nh):
    x,y=ea.T; Bw=np.stack([x*y**i for i in range(nw)],1); Bh=np.stack([y**i for i in range(nh)],1)
    cw=np.linalg.lstsq(Bw,eb[:,0],rcond=None)[0]; ch=np.linalg.lstsq(Bh,eb[:,1],rcond=None)[0]
    g=lambda X:np.c_[X[:,0]*sum(c*X[:,1]**i for i,c in enumerate(cw)),sum(c*X[:,1]**i for i,c in enumerate(ch))]
    return g,rms(g(ea)-eb),cw,ch
if __name__=='__main__':
    print('left/right jewel %.2f scarab %.2f of 100; before slide scarab %.2f'%(100*da,100*db,100*even_sides(b0,tw)[1]))
    print('size and turn only %.2f'%(100*procrustes(b,a)[1])); P=np.c_[np.ones(114),a]; print('one stretch %.2f'%(100*rms(P@np.linalg.lstsq(P,b,rcond=None)[0]-b)))
    for q in ((1,2),(2,2),(3,2),(3,3),(4,2),(4,3),(4,4),(5,4),(5,5)): g,r,cw,ch=rule(*q); print(q,'%.2f'%(100*r),cw.round(2),ch.round(2))
    X=np.stack(np.meshgrid(np.linspace(-.35,.35,141),np.linspace(-.2,1.05,251)),-1).reshape(-1,2); I=inside(outline(a,ix),X); J=np.linalg.det(jac(f,X)); print('lam',lam,'det inside %.2f to %.2f, outside %.2f to %.2f'%(J[I].min(),J[I].max(),J[~I].min(),J[~I].max()))
    print('shield corners: grid says',f(fa(CY['held'])).round(3).tolist(),'they are',fb(SC['held']).round(3).tolist())
    # each corner left out in turn: what does the grid say of it?
    c=sorted({v[0] for v in ix.values()}|{v[-1] for v in ix.values()}); e=[]
    for i in c:
        k=np.arange(114)!=i; near=[j for v in ix.values() for m,j in enumerate(v) if i in (v[max(0,m-1)],v[min(len(v)-1,m+1)]) and j!=i]; k[near]=False
        g=Spline(a[k],b[k],lam); e.append(np.hypot(*(g(a[i:i+1])[0]-b[i])))
    print('corners left out with their neighbours: median miss %.2f, worst %.2f of 100'%(100*np.median(e),100*max(e)))
    for leg in ('front','middle','hind'):
        l=lambda B,L,s:np.linalg.norm(np.diff(B['legs'][leg+s],axis=0),axis=1)/L
        A_,B_=(np.array([l(B,L,s) for s in 'LR']) for B,L in ((CY,La),(SC,Lb)))
        print(leg,'jewel',A_.round(3).tolist(),'scarab',B_.round(3).tolist())
    d=np.linalg.norm(f(X[I])-f0(X[I]),axis=1); print('grid with slid points against grid with equal steps: rms %.2f worst %.2f of 100'%(100*np.sqrt((d**2).mean()),100*d.max()))
    J0=np.linalg.det(jac(f0,X[I])); l,l0=np.log2(J[I].clip(1e-3)),np.log2(J0.clip(1e-3)); print('local size, slid against equal: r %.2f, rms %.2f of a doubling'%(np.corrcoef(l,l0)[0,1],np.sqrt(((l-l0)**2).mean())))
