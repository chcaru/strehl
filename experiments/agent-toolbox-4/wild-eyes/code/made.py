"""A made scene through a known aperture. Two sheets: a bent, textured shell (planes 40 to 85) and a nearer bar (plane 100), which
hides what is behind it; 150 glints, each with its own light over the aperture g(u) = 1 + a.u, a third of them even
(a = 0), some half dark. Planes are the mean over 397 points of the aperture. Photon and read noise. Saves planes,
true views at u = -.6, 0, .6 and the glints."""
import numpy as np, cv2, scipy.fft as F, json
rng=np.random.default_rng(7); cv2.setNumThreads(4)
N=512; K=130; r=.42; k0=70.; yy,xx=np.mgrid[:N,:N].astype(np.float32)
def tex(s,seed):
    g=np.random.default_rng(seed); a=sum(cv2.GaussianBlur(g.normal(size=(N,N)).astype(np.float32),(0,0),q)*q for q in (.8,2,6,18)); a=(a-a.mean())/a.std(); return s*np.exp(.45*a)
z1=lambda x,y:85-45*((x-60)/N)**2*1.35-6*np.sin(y/80); T1=tex(120,1); T2=tex(160,2)
bar=lambda x:(1/(1+np.exp(-(x-330)/.6)))*(1/(1+np.exp((x-400)/.6)))
g=[]
while len(g)<150:
    x,y=rng.uniform(30,N-30,2)
    if 295<x<435 or any(np.hypot(x-q['x'],y-q['y'])<16 for q in g): continue
    m,t=(0 if len(g)%3==0 else rng.uniform(.2,.95)),rng.uniform(0,2*np.pi); g.append(dict(x=float(x),y=float(y),z=float(z1(x,y)),a=[float(m*np.cos(t)),float(m*np.sin(t))],kind='tilt' if len(g)%7 else 'half',flux=float(np.exp(rng.uniform(np.log(1.5e4),np.log(1.2e5))))))
def light(q,u):
    if q['kind']=='half' and q['a']!=[0,0]:
        d=np.array(q['a'])/np.hypot(*q['a']); return float(1+np.tanh((d@u)/.05))
    return 1+q['a'][0]*u[0]+q['a'][1]*u[1]
def view(u):
    X,Y=xx.copy(),yy.copy()
    for _ in range(12): d=z1(X,Y)-k0; X,Y=xx+r*u[0]*d,yy+r*u[1]*d
    v=cv2.remap(T1.astype(np.float32),X.astype(np.float32),Y.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
    for q in g:
        cx,cy=q['x']-r*u[0]*(q['z']-k0),q['y']-r*u[1]*(q['z']-k0); a,b=int(cx)-6,int(cy)-6; s=np.s_[max(b,0):b+13,max(a,0):a+13]
        v[s]+=q['flux']*light(q,u)*np.exp(-((xx[s]-cx)**2+(yy[s]-cy)**2)/2/.8**2)/(2*np.pi*.64)
    d=100-k0; Xb,Yb=xx+r*u[0]*d,yy+r*u[1]*d; m=bar(Xb); b=cv2.remap(T2.astype(np.float32),Xb.astype(np.float32),Yb.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT); return v*(1-m)+b*m
if __name__=='__main__':
    U=[(0.,0.)]+[(((i/11))*np.cos(2*np.pi*(j+.5*(i%2))/(6*i)),(i/11)*np.sin(2*np.pi*(j+.5*(i%2))/(6*i))) for i in range(1,12) for j in range(6*i)]; U=np.array(U); rad=np.hypot(*U.T).round(4)
    W=np.array([((min(1,q+1/22))**2-(max(0,q-1/22))**2)/(rad==q).sum() for q in rad]); W/=W.sum(); print(len(U),W.min(),W.max())
    wy=2*np.pi*F.fftfreq(N)[:,None]; wx=2*np.pi*F.rfftfreq(N)[None]; P=np.zeros((K,N,N//2+1),np.complex64)
    for i,(u,w) in enumerate(zip(U,W)):
        f=F.rfft2(view(u).astype(np.float32),workers=4)*w; step=np.exp(-1j*r*(u[0]*wx+u[1]*wy)); ph=np.exp(1j*r*k0*(u[0]*wx+u[1]*wy))*f
        for k in range(K): P[k]+=ph; ph=ph*step
    A=np.stack([F.irfft2(p,(N,N)) for p in P]); A0=np.maximum(A,0); A1=A0+rng.normal(size=A.shape)*np.sqrt(A0*.25+4)    # noise near that of a half-size plane
    np.save('../m/made.npy',A1.astype(np.float32)); np.save('../m/made-clean.npy',A0.astype(np.float32)); np.save('../m/made-true.npy',np.stack([view((u,0.)) for u in (-.6,0.,.6)]).astype(np.float32)); json.dump(g,open('../m/made.json','w')); print(A0.max(),np.median(A0))
