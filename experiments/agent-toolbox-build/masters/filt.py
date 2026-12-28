from lie1 import *
sys.path.insert(0,'C:/strehl-scratch/impl/wt/tb-masters/scripts'); import bench
L=sys.modules['bench.lies_on']
root=lambda v: np.sign(v)*np.sqrt(np.abs(v))
def share(m,f,dom,cross,R=5,step=8,var=False,hub=False):
    near=L._glints(m,f); far=cv2.erode((~near).astype(np.uint8),np.ones((2*R-1,)*2,np.uint8))>0
    i,j=np.indices(far.shape)//40; odd=(i+j)%2==0; fit,ask=(np.flatnonzero((far&s).ravel()) for s in(odd,~odd)); fit,ask=(v[::max(1,len(v)//40000)] for v in(fit,ask))
    F=root(f) if dom else f; D=(root(m)-root(f)) if dom else m-f; W=np.ones(f.shape[:2]) if dom else 1/np.sqrt(np.maximum(f[...,1],.002))
    if hub:  # noise-like floor
        W=1/(np.sqrt(L.blur((D**2).sum(2),4))+1e-3)
    A,B=[],[]; w=W.ravel()
    for c in range(3):
        for a in range(R+1):
            for b in range(R+1):
                k=np.zeros((2*R+1,)*2,np.float32); k[[R+a,R+a,R-a,R-a],[R+b,R-b]*2]=1; k/=k.sum(); k[R,R]-=1
                if a or b: v=cv2.filter2D(F[...,c],-1,k).ravel(); A.append(v[fit]*w[fit]); B.append(v[ask]*w[ask])
    A,B=np.stack(A,1).astype(float),np.stack(B,1).astype(float); out=[]
    for c in range(3):
        q=np.s_[:] if cross else np.s_[:,35*c:35*c+35]; y,z=((D[...,c].ravel()*w)[s].astype(float) for s in(fit,ask))
        k=np.linalg.lstsq(A[q],y,rcond=None)[0]; r=z-B[q]@k; out.append(1-(r**2).sum()/(z**2).sum())
    return np.round(out,2)
if __name__=='__main__':
    for n in WIN:
        x,y,w,h=where(n); c=np.s_[64:-64,64:-64]; F={k:np.array(np.load(GL+f'{k}2-{n}.npy',mmap_mode='r')[c]) for k in('both','on','cure')}; g=lambda p: strip(p,x+64,y+64,w-128,h-128); n_,c_=g(N),g(C); p=n_.copy(); p[400:700,400:700]=F['on'][400:700,400:700]
        for s,m,f in(('N/both',n_,'both'),('N/on',n_,'on'),('on/both',F['on'],'both'),('N 300 on',p,'both'),('N/cure',n_,'cure')):
            print(n,f'{s:<10}',*(f'{nm} {share(m,F[f],*a)}' for nm,a in(('lin',(0,0)),('lin x',(0,1)),('root',(1,0)),('root x',(1,1)),('root x eq',(1,1,5,8,False,True)))),flush=True)
