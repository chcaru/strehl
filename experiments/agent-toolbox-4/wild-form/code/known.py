"""The bend read by eye against the bend that was planted"""
import sys; sys.path.insert(0,'G:/strehl-work/tb4-wild-form/code')
from form import *; from bend import forth; from reading import BENT; from pen import *; import json,cv2
def stiff(a,b,miss=.0047):
    lo,hi=1e-6,1e-1
    for _ in range(30):
        l=np.sqrt(lo*hi); f=Spline(a,b,l)
        if rms(f(a)-b)<miss: lo=l
        else: hi=l
    return f,l
def outline(a,ix): return np.vstack([a[ix['headL'][::-1]],a[ix['headR'][1:]],a[ix['eyeR'][1:]],a[ix['cheekR'][1:]],a[ix['shieldR'][1:]],a[ix['wingR']],a[ix['wingL'][::-1]],a[ix['shieldL'][::-1]],a[ix['cheekL'][::-1]],a[ix['eyeL'][::-1][1:-1]]])
def inside(poly,X): p=poly.astype('f4')[:,None]; return np.array([cv2.pointPolygonTest(p,(float(q[0]),float(q[1])),False)>=0 for q in X])
if __name__=='__main__':
    PA,ix=trunk(CY); fa,ga,La=frame(PA,ix,CY); a=fa(PA); PC,_=trunk(BENT); c=(PC-[3500,1500])/6200
    T=forth(json.load(open('key-warp.json'))); t=T(a)
    print('size of the bend (size and turn out): %.2f of 100'%(100*procrustes(t,a)[1]))
    print('points read: off by rms %.2f of 100, corners only'%(100*rms(c-t)), {k:(100*np.linalg.norm((c-t)[ix[k][-1]])).round(2) for k in ix})
    X=np.stack(np.meshgrid(np.linspace(-.35,.35,71),np.linspace(-.12,1.05,118)),-1).reshape(-1,2); X=X[inside(outline(a,ix),X)]; Y=T(X)
    Lt=np.log2(np.linalg.det(jac(T,X)))
    def say(n,f):
        e=np.linalg.norm(f(X)-Y,axis=1); La_=np.log2(np.linalg.det(jac(f,X)).clip(1e-6)); print('%-34s place: rms %.2f, worst %.2f of 100;  local size: rms %.2f of a doubling, r %.2f'%(n,100*np.sqrt((e**2).mean()),100*e.max(),np.sqrt(((La_-Lt)**2).mean()),np.corrcoef(La_,Lt)[0,1])); return e
    f,l=stiff(a,c); print('stiffness',l,'spread of true local size %.2f'%Lt.std())
    e=say('the grid as read',f); say('stiffness 0',Spline(a,c)); say('true points, same stiffness',Spline(a,t,l))
    P=np.c_[np.ones(len(a)),a]; A_=np.linalg.lstsq(P,c,rcond=None)[0]; say('one stretch only (affine)',lambda Z:np.c_[np.ones(len(Z)),Z]@A_)
    z=procrustes(c,a); xa,xc=a.mean(0),c.mean(0); u,s,v=np.linalg.svd((a-xa).T@(c-xc)); R=u@v; k=z[2]; say('no bend (size and turn only)',lambda Z:k*(Z-xa)@R+xc)
    # a wrong pairing: left taken for right along the wing cases only
    r=np.random.default_rng(0); c2=c.copy(); w=ix['wingL'][1:-1]; c2[w]=c[np.roll(w,4)]; say('control: one edge slid by 4 points',stiff(a,c2)[0])
    np.savez('known.npz',X=X,Y=Y,e=e)
    from slide import slide,lines; sl=slide(a,c,ix,lines(BENT,lambda z:(np.asarray(z)-[3500,1500])/6200)); f=stiff(a,sl)[0]; say('the grid, points slid on their edges',f)
    S=900.; W,H=1500,1250; p=Page(W,H); img=np.load('bent.npy').astype('f4')/65535
    to=lambda Z:np.asarray(Z)*S+[750,220]
    p.photo(img,np.array([[6200/S,0,3500-750*6200/S],[0,6200/S,1500-220*6200/S]]))
    xs=np.arange(-7,8)*.05; ys=np.arange(-3,22)*.05; q=np.linspace(0,1,300)
    G=[np.c_[np.full(300,x),ys[0]+q*(ys[-1]-ys[0])] for x in xs]+[np.c_[xs[0]+q*(xs[-1]-xs[0]),np.full(300,y)] for y in ys]
    p.lines([to(T(g)) for g in G],INK,.8,.75); p.lines([to(f(g)) for g in G],(255,90,60),.8,.95); p.word(40,34,'A bend known to the key only. White: the true grid. Coral: the grid from points read by eye, key unopened. Rms 0.7 of 100 parts of the length.',20,'fact',INK); p.save('out/known-bend.jpg')
