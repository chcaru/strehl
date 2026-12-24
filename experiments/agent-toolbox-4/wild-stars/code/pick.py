"""python pick.py NAME R_PER_PLANE N : compact lone stars -> patches (star, plane, y, x) of the three colours"""
import sys, numpy as np, cv2
n,r,N=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); lim=int(sys.argv[4]); a=np.load(f'../m/{n}-cand.npy'); A={c:np.load(f'../m/{n}-{c}.npy',mmap_mode='r') for c in 'gbr'}; K,h,w=A['g'].shape
R=int(r*N)+9; yy,xx=np.mgrid[-R:R+1,-R:R+1]; rad=np.hypot(xx,yy); out=[]
for q in a:
    x,y,k=q[:3].astype(int)
    if not(R<=x<w-R and R<=y<h-R and N<=k<K-N): continue
    f=np.asarray(A['g'][k,y-R:y+R+1,x-R:x+R+1]); b=np.percentile(f,30); fl=lambda t:(f[rad<t]-b).sum(); comp=fl(2.6)/fl(9.5)
    # light that enters the patch from outside, at both ends and half way
    dirt=[]
    for j in (-N,-N//2,N//2,N):
        p=np.asarray(A['g'][k+j,y-R:y+R+1,x-R:x+R+1]); rr=r*abs(j); ring=(rad>rr+4)&(rad<rr+9); c=p[rad<rr*.8+1].mean()-np.median(p[ring]); dirt.append(p[ring].std()/max(c,1e-3))
    out.append((x,y,k,q[3],comp,max(dirt)))
o=np.array(out); sc=o[:,4]-1.0*o[:,5]; o=o[np.argsort(-sc)]; keep=[]
for q in o:
    if all(np.hypot(q[0]-p[0],q[1]-p[1])>1.0*r*N for p in keep): keep.append(q)
    if len(keep)==lim: break
o=np.array(keep); print(n,len(o)); print(o[:8].round(2)); print(o[-5:].round(2))
P=np.stack([np.stack([np.asarray(A[c][k-N:k+N+1,y-R:y+R+1,x-R:x+R+1]) for c in 'gbr']) for x,y,k in o[:,:3].astype(int)]); np.savez(f'../m/{n}-stars.npz',P=P.astype(np.float32),o=o,N=N,r=r); print(P.shape)
t=lambda q,m:(255*np.clip(q/m,0,1)**(1/2.2)).astype(np.uint8); rows=[np.concatenate([cv2.resize(t(P[i,0,N+j],P[i,0,N+j].max()),(80,80),interpolation=cv2.INTER_CUBIC) for j in range(-N,N+1,max(N//5,1))],1) for i in range(min(len(o),40))]
m=len(rows)//4; cv2.imwrite(f'../see/{n}-picked.png',np.concatenate([np.concatenate(rows[i*m:(i+1)*m],0) for i in range(4)],1))
