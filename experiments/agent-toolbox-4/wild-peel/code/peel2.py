"""Two surfaces at one address, solved from all placed planes of one window.

Plane k holds  I_k = B(k - zu) * U + B(k - zl) * L + noise. Light adds; each surface is blurred by its own
distance from plane k, and B is the lens's blur as measured in this very stack. In a small tile, at each
spatial frequency, that is a few dozen equations in two unknowns. Three things are added to least squares:
light is never negative; a residual the blur cannot explain (a glint fills only part of the lens) is held
down, not fitted; and each surface's own strength at each size of detail is learnt from the first answer.
Levels of a pyramid let a small tile serve a wide blur. `trust`: the share of a layer's light at that size
that the planes decide; the rest is only an even split.
"""
import numpy as np, torch, cv2
torch.set_num_threads(4); cv2.setNumThreads(4)

def solve(I,ks,zu,zl,mu,ml,blur,level,radius=.45,T=64,rounds=6,reach=15,eps=.04,div=2,batch=24,inside=None,say=False,rob=3.,positive=True):
    K,h,w,C=I.shape; s=2**level; hop=T//div
    win=torch.hann_window(T,periodic=True).sqrt(); W2=win[:,None]*win[None]; w2=W2**2
    fy=torch.fft.fftfreq(T)[:,None].expand(T,T//2+1); fx=torch.fft.rfftfreq(T)[None].expand(T,T//2+1)
    rho=(fy**2+fx**2).sqrt()/s; ring=(rho*s*T).round().long().clamp(max=T//2); nring=T//2+1
    dup=torch.full((T,T//2+1),2.); dup[:,0]=dup[:,-1]=1; cnt=torch.zeros(nring).index_add_(0,ring.flatten(),dup.flatten())
    rings=lambda p:torch.zeros(*p.shape[:-2],nring).index_add_(-1,ring.flatten(),(p*dup).flatten(-2))/cnt
    pad=T; H=h+2*pad; X=w+2*pad
    OU=torch.zeros(H,X,C);OL=torch.zeros(H,X,C);N=torch.zeros(H,X);TU=torch.zeros(H,X);TL=torch.zeros(H,X);RS=torch.zeros(H,X)
    def idx(n): i=np.arange(-pad,n+pad)%(2*n-2); return np.where(i>=n,2*n-2-i,i)
    iy=idx(h); ix=idx(w); P2=lambda a:a[np.ix_(iy,ix)]
    zu,zl,mu,ml=map(P2,(zu,zl,mu,ml)); ins=None if inside is None else P2(inside)
    ks=torch.as_tensor(np.asarray(ks),dtype=torch.float32); kmax=reach*s; ks_ok=torch.as_tensor(np.arange(K)%max(1,s//2)==0); c=T//2; F2=torch.fft.rfft2; inv=lambda a:torch.fft.irfft2(a,s=(T,T))
    band=((rho*s>.12)&(rho*s<=.27)).float()*dup
    for y in range(0,H-T+1,hop):
        cols=np.arange(0,X-T+1,hop)
        if ins is not None: cols=cols[[ins[y:y+T,x:x+T].any() for x in cols]]
        if len(cols)==0: continue
        at=lambda a:torch.as_tensor(a[y+c,cols+c].copy()).float()
        zuT,zlT,muT,mlT=map(at,(zu,zl,mu,ml))
        nr=lambda z,m:((ks[None]-z[:,None]).abs()<=kmax)&(m[:,None]>0)
        use=((nr(zuT,muT)|nr(zlT,mlT)).any(0)&ks_ok).nonzero()[:,0].numpy(); ry=iy[y:y+T]; lo,hi=ry.min(),ry.max()+1
        R=torch.as_tensor(np.stack([np.asarray(I[k,lo:hi],np.float32) for k in use]))[:,ry-lo][:,:,ix]
        for q in range(0,len(cols),batch):
            cc=cols[q:q+batch]; sl=slice(q,q+batch); n=len(cc)
            b=torch.stack([R[:,:,x:x+T] for x in cc]).permute(0,1,4,2,3)*W2                        # n,k,C,T,T
            du=ks[use][None]-zuT[sl][:,None]; dl=ks[use][None]-zlT[sl][:,None]; k_=(slice(None),slice(None),None,None)
            hu=blur(du[k_],rho); hl=blur(dl[k_],rho); on=((nr(zuT[sl],muT[sl])|nr(zlT[sl],mlT[sl]))[:,use]).float()
            Mu=muT[sl][:,None,None];Ml=mlT[sl][:,None,None]
            F=F2(b); pw=rings((F.abs()**2).mean(2)); noise=pw[...,int(nring*.7):].mean(-1).quantile(.15,dim=1)[:,None,None]
            sig=(pw.amax(1)-noise[:,0]).clamp(min=0)+.02*noise[:,0]; pu=pl=sig[:,ring]
            # planes near each other fail in the same way: the blur's error is counted for a few planes, not for all
            rk=lambda d:(radius*d.abs()/s/T)[k_]; many=on.sum(1)[:,None,None,None]/6+1
            U=L=None; Vu=Vl=torch.zeros(n,C,T,T); Du=Dl=torch.zeros(n,C,T,T); D=b; Ff=F
            for r in range(rounds):
                eu=(eps**2+rk(du)**2)*pu[:,None]*Mu[:,None]; el=(eps**2+rk(dl)**2)*pl[:,None]*Ml[:,None]
                wt=on[k_]/(noise[:,None]+many*(eu+el)); lu=1/(pu*Mu+1e-7*sig[:,ring]+1e-9); ll=1/(pl*Ml+1e-7*sig[:,ring]+1e-9)
                a11=(wt*hu*hu).sum(1)+lu; a22=(wt*hl*hl).sum(1)+ll; a12=(wt*hu*hl).sum(1)
                b1=((wt*hu)[:,:,None]*Ff).sum(1); b2=((wt*hl)[:,:,None]*Ff).sum(1); det=a11*a22-a12**2
                tu,tl=1-lu*a22/det,1-ll*a11/det
                if positive and r>0:                                                               # light is not negative
                    # held where the planes are weak: the push scales with the weaker of the two surfaces' evidence
                    g=.3*(det/(a11+a22)).mean((1,2),keepdim=True); a11p,a22p=a11+g,a22+g; b1=b1+g[:,None]*F2(Vu-Du); b2=b2+g[:,None]*F2(Vl-Dl); det=a11p*a22p-a12**2
                else: a11p,a22p=a11,a22
                Uf=(a22p[:,None]*b1-a12[:,None]*b2)/det[:,None]; Lf=(a11p[:,None]*b2-a12[:,None]*b1)/det[:,None]; U,L=inv(Uf),inv(Lf)
                if r==0: Du=torch.zeros_like(U);Dl=torch.zeros_like(L)
                Vu=(U+Du).clamp(min=0); Vl=(L+Dl).clamp(min=0); Du=Du+U-Vu; Dl=Dl+L-Vl
                if r==rounds-1: break
                fu,fl=F2(Vu),F2(Vl); e=b-inv(hu[:,:,None]*fu[:,None]+hl[:,:,None]*fl[:,None])
                t=rob*e.abs().flatten(3)[...,::7].median(-1).values[...,None,None]+1e-3; e2=torch.minimum(torch.maximum(e,-t),t); Ff=F2(b-e+e2)
                if r>=1:
                    fl0=.02*noise[:,0]
                    pu=(rings((fu.abs()**2).mean(1))+fl0)[:,ring]; pl=(rings((fl.abs()**2).mean(1))+fl0)[:,ring]
            lay=lambda t,p:(t*band*p).sum((1,2))/(band*p).sum((1,2))
            tu,tl=lay(tu,pu),lay(tl,pl); U,L=(Vu,Vl) if positive else (U,L); es=(e.abs()*on[k_][:,:,None]).mean((1,2)); U,L=U*W2,L*W2
            for i,x in enumerate(cc):
                p=(slice(y,y+T),slice(x,x+T)); OU[p]+=U[i].permute(1,2,0); OL[p]+=L[i].permute(1,2,0); N[p]+=w2; TU[p]+=w2*tu[i]; TL[p]+=w2*tl[i]; RS[p]+=W2*es[i]
        if say and (y//hop)%30==0: print('level',level,'row',y,'of',H,len(cols),'tiles',len(use),'planes',flush=True)
    seen=N>1e-3; N=N.clamp(min=1e-3); cut=lambda a:(a/(N[...,None] if a.ndim==3 else N))[pad:pad+h,pad:pad+w].numpy()
    return cut(OU),cut(OL),cut(TU),cut(TL),cut(RS)

def join(parts):
    out=parts[-1]
    for p in parts[-2::-1]:
        size=(p.shape[1],p.shape[0]); out=p+cv2.pyrUp(out-cv2.pyrDown(p),dstsize=size)
    return out
def small(a,l):
    for _ in range(l): a=cv2.pyrDown(a)
    return a
EPS=(.04,.06,.1,.3,.4)   # the blur's own error, larger where a glint's glow reaches
def peel(I,ks,zu,zl,mu,ml,blur,levels=5,inside=None,**kw):
    import time; t0=time.time(); got=[(solve(I[l],ks,small(zu,l),small(zl,l),small(mu,l),small(ml,l),blur,l,eps=EPS[l],inside=None if inside is None else small(inside,l)>0,**kw),print('level',l,'%.0f s'%(time.time()-t0),flush=True))[0] for l in range(levels)]
    return join([g[0] for g in got]),join([g[1] for g in got]),[g[2] for g in got],[g[3] for g in got],[g[4] for g in got]
