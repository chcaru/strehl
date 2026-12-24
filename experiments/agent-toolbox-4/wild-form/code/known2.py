from slide import *; from bend import forth; from known import stiff,outline,inside; from reading import BENT; import json
from concurrent.futures import ProcessPoolExecutor
PA,ix=trunk(CY); fa,ga,La=frame(PA,ix,CY); a=fa(PA); X=np.stack(np.meshgrid(np.linspace(-.35,.35,36),np.linspace(-.12,1.05,59)),-1).reshape(-1,2); X=X[inside(outline(a,ix),X)]
def judge(f,T,Y):
    e=np.linalg.norm(f(X)-Y,axis=1); l=np.log2(np.linalg.det(jac(f,X)).clip(1e-3)); m=np.log2(np.linalg.det(jac(T,X))); return 100*np.sqrt((e**2).mean()),100*e.max(),np.corrcoef(l,m)[0,1]
def flat(b):
    P=np.c_[np.ones(len(a)),a]; A_=np.linalg.lstsq(P,b,rcond=None)[0]; return lambda Z:np.c_[np.ones(len(Z)),Z]@A_
def one(seed):
    r=np.random.default_rng(seed)
    while 1:
        h=r.uniform(0,2*np.pi,5); q=2*np.pi/r.uniform(.7,1.8,5)
        k=dict(wide=r.uniform(.6,1.4),long=r.uniform(.9,1.1),taper=r.uniform(-.8,.8),belly=r.uniform(-1.2,1.2),waves=np.stack([q*np.cos(h),q*np.sin(h),r.uniform(0,6.28,5),*r.normal(0,.03,(2,5))],1).tolist())
        from bend import back
        Z=np.stack(np.meshgrid(np.linspace(-.42,.42,30),np.linspace(-.25,1.2,50)),-1).reshape(-1,2); d=np.linalg.det(jac(back(k),Z))
        if d.min()<.25: continue
        T=forth(k); Y=T(X); t=T(a); left=judge(flat(t),T,Y)[0]
        if 2.5<left<6: break
    # the edges as an eye would type them: the true line, 0.2 % off at each vertex; points at equal steps
    B=dict(curves={c:T(fa(even(v,max(len(v),4))))+r.normal(0,.0015,(max(len(v),4),2)) for c,v in CY['curves'].items()}); c,_=trunk(B)
    s=slide(a,c,ix,lines(B,lambda z:z)); return [left,*judge(stiff(a,c)[0],T,Y),*judge(stiff(a,s)[0],T,Y),*judge(stiff(a,t)[0],T,Y)]
if __name__=='__main__':
    PC,_=trunk(BENT); fc=lambda z:(np.asarray(z)-[3500,1500])/6200; c=fc(PC); T=forth(json.load(open('key-warp.json'))); Y=T(X)
    print('read by eye, equal steps: rms, worst, r',np.round(judge(stiff(a,c)[0],T,Y),2)); s=slide(a,c,ix,lines(BENT,fc)); print('read by eye, points slid        ',np.round(judge(stiff(a,s)[0],T,Y),2))
    with ProcessPoolExecutor(4) as ex: R=np.array(list(ex.map(one,range(40))))
    np.save('known2.npy',R); n=['stretch only: rms','equal: rms','worst','r','slid: rms','worst','r','true points: rms','worst','r']
    for i,k in enumerate(n): print('%-18s median %.2f  (%.2f to %.2f)'%(k,*np.percentile(R[:,i],[50,10,90])))
    print('slid better than equal in',(R[:,4]<R[:,1]).sum(),'of',len(R))
