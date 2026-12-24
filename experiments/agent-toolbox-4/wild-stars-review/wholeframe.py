"""python wholeframe.py NAME place|find|patches : glints over the WHOLE frame of a stack of raw greens (green.py), not in one window.
place: each plane against the next, by phase correlation of tiles near their focus, one similarity a pair (own reckoning, the engine's map is not used).
find: bright lone points of the unclipped base exposure. patches: each point through its planes, moved by whole pixels only; the fraction left over is handed to the fit."""
import sys, os, numpy as np, cv2, scipy.fft as sf
from scipy.ndimage import maximum_filter
from phase import Stack, G, H, W
cv2.setNumThreads(4); n,what=sys.argv[1:3]; S=Stack(n); K=S.K; T=128
def subshift(a,b):
    w=np.outer(np.hanning(T),np.hanning(T)); f=lambda q:sf.fft2((q-q.mean())*w); A,B=f(a),f(b); fy=np.fft.fftfreq(T)[:,None]; fx=np.fft.fftfreq(T)[None]; k=np.hypot(fy,fx); C=A*np.conj(B); r=sf.ifft2(C/(abs(C)+1e-9)*(k<.25)*(k>.015)).real; y,x=np.unravel_index(r.argmax(),r.shape); d=np.array([(y+T//2)%T-T//2,(x+T//2)%T-T//2],float); m=(k<.12)&(k>.015)
    for _ in range(3): D=C*np.exp(2j*np.pi*(fy*d[0]+fx*d[1])); X=-2*np.pi*np.stack([np.broadcast_to(fy,k.shape)[m],np.broadcast_to(fx,k.shape)[m]],1); q=abs(D[m]); d=d+np.linalg.lstsq(X*q[:,None],np.angle(D[m])*q,rcond=None)[0]
    return -d                                                         # b at p+d shows what a shows at p
if what=='place':
    arg=S.E.argmax(0); good=(S.E.max(0)>8*np.median(S.E,0))&(S.M.max(0)>40); P=np.zeros((K,3,2)); P[:,1:]=np.eye(2)[None]; R=[]; prev=np.asarray(S.plane(0)).astype(np.float32); rng=np.random.default_rng(0); acc=np.zeros((K,4))
    for i in range(1,K):
        cur=np.asarray(S.plane(i)).astype(np.float32); c=np.argwhere(good&(abs(arg-i)<=5)); c=c[(c[:,0]>0)&(c[:,0]<H//T-1)&(c[:,1]>0)&(c[:,1]<W//T-1)]; rng.shuffle(c); d=[]
        for j,k in c[:220]: a=prev[j*T:j*T+T,k*T:k*T+T]; b=cur[j*T:j*T+T,k*T:k*T+T]; lim=np.median(a)*6; d.append((j*T+T/2-H/2,k*T+T/2-W/2,*subshift(np.minimum(a,lim),np.minimum(b,lim))))
        d=np.array(d); y,x=d[:,0],d[:,1]; ok=np.hypot(d[:,2],d[:,3])<6
        for _ in range(6):                                             # dy = ty + s y - r x ; dx = tx + s x + r y
            A=np.concatenate([np.stack([1+0*y,0*y,y,-x],1),np.stack([0*y,1+0*y,x,y],1)]); v=np.concatenate([d[:,2],d[:,3]]); m=np.concatenate([ok,ok]); p=np.linalg.lstsq(A[m],v[m],rcond=None)[0]; e=np.hypot(d[:,2]-A[:len(d)]@p,d[:,3]-A[len(d):]@p); ok=e<max(3*np.median(e[ok]),.05)
        acc[i]=acc[i-1]+p; R.append(np.median(e[ok])); prev=cur
        if i%15==0: print(i,len(d),ok.sum(),p.round(5),'median miss',round(R[-1],3),flush=True)
    np.save(G+f'm/place-{n}.npy',acc)                                  # sums of small similarities: point p of plane 0 stands at p + (ty+s y - r x, tx+s x + r y) in plane i
def where(acc,k0,y,x):                                                 # a point at y,x in plane k0: its place in every plane
    y0,x0=y-H/2,x-W/2; f=lambda q,y,x:np.stack([q[:,0]+q[:,2]*y-q[:,3]*x,q[:,1]+q[:,2]*x+q[:,3]*y],1); return np.array([y,x])+f(acc-acc[k0],y0,x0)
if what=='find':
    top=np.zeros((H,W),np.float32); arg=np.zeros((H,W),np.uint8)
    for i in range(K): g=cv2.GaussianBlur(np.asarray(S.plane(i)).astype(np.float32)/2,(0,0),.8); m=g>top; top[m]=g[m]; arg[m]=i
    np.save(G+f'm/top-{n}.npy',top); np.save(G+f'm/arg-{n}.npy',arg); print(n,'done')
if what=='patches':
    N,r,FAR=int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]); top=np.load(G+f'm/top-{n}.npy'); arg=np.load(G+f'm/arg-{n}.npy'); acc=np.load(G+f'm/place-{n}.npy'); R=int(r*N)+9; yy,xx=np.mgrid[-R:R+1,-R:R+1]; rad=np.hypot(xx,yy)
    pk=(top==maximum_filter(top,25))&(top>400)&(top<14000); ys,xs=np.nonzero(pk); print('peaks',len(ys)); planes=[S.plane(i) for i in range(K)]; out=[]; rng=np.random.default_rng(0); q=rng.permutation(len(ys)); ALL=[]; DD=[]
    for a in q:
        y,x=ys[a],xs[a]; k=int(arg[y,x])
        if not(N<=k<K-N and R+45<y<H-R-45 and R+45<x<W-R-45): continue
        p=where(acc,k,y,x); I=lambda j:tuple(np.rint(p[k+j]).astype(int)); cut=lambda j:np.asarray(planes[k+j][I(j)[0]-R:I(j)[0]+R+1,I(j)[1]-R:I(j)[1]+R+1]).astype(np.float32)/2
        f=cut(0); b=np.percentile(f,30); fl=lambda t:(f[rad<t]-b).sum(); comp=fl(2.6)/max(fl(9.5),1)
        ALL.append((f.max(),b,comp))
        if f.max()>14500 or comp<.35 or f.max()<30*max(b,1)**.5: continue
        dirt=[]
        for j in (-N,-N//2,N//2,N): c=cut(j); rr=r*abs(j); ring=(rad>rr+4)&(rad<rr+9); s=c[rad<rr*.8+1].mean()-np.median(c[ring]); dirt.append(c[ring].std()/max(s,1e-3))
        DD.append(max(dirt))
        if max(dirt)<FAR: out.append((x,y,k,top[y,x],comp,max(dirt)))
    A=np.array(ALL); print('inside',len(A),'compactness',np.percentile(A[:,2],[50,90,99]).round(2),'pass',len(DD),'dirt',np.percentile(DD,[0,1,5,20,50]).round(2),flush=True)
    o=np.array(out); o=o[np.argsort(-(o[:,4]-o[:,5]))]; keep=[]
    for v in o:
        if all(np.hypot(v[0]-w[0],v[1]-w[1])>r*N*1.2 for w in keep): keep.append(v)
    o=np.array(keep); P=np.zeros((len(o),2*N+1,2*R+1,2*R+1),np.float32); F=np.zeros((len(o),2*N+1,2),np.float32)
    for i,(x,y,k) in enumerate(o[:,:3].astype(int)):
        p=where(acc,k,y,x)
        for j in range(-N,N+1): v=np.rint(p[k+j]).astype(int); P[i,j+N]=np.asarray(planes[k+j][v[0]-R:v[0]+R+1,v[1]-R:v[1]+R+1]).astype(np.float32)/2; F[i,j+N]=p[k+j]-v
    np.savez(G+f'm/raw-{n}.npz',P=P,F=F,o=o,N=N,r=r); print(n,'lone points',len(o),'dirt',np.percentile(o[:,5],[10,50,90]).round(3) if len(o) else '','compact',np.median(o[:,4]).round(2),'where y',np.percentile(o[:,1],[5,50,95]).round(),'x',np.percentile(o[:,0],[5,50,95]).round())
