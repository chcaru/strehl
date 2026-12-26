"""Question 9: why the area at half its OWN top grows with the mend while the glints look narrower. Four areas a glint: over half its own top; over half the sharp top; over fixed light (3,000 and 8,000 DN); and how much of that is the same px as in the sharp plane.  Then the tiles of reviews/qf-glintshape/tiles.py: fine marks against the sharp plane, and light that no plane near it holds.
    python -B shape.py"""
import cv2
from scipy import ndimage as nd
from mine import *
from win import *
guard()
A={k:fold(k)[...,1] for k in ('today','mend')}; H,V=A['today'].shape; R='G:/strehl-work/qf-review-joinblack/'; b3=lambda g:cv2.blur(np.ascontiguousarray(g),(3,3))
P=np.load(R+'glints-mend.npy'); own=np.zeros((len(P),96,96),'f4')
for q,p in planes('mend',only=set(P[:,2].tolist()),colour=1):
    for k in np.flatnonzero(P[:,2]==q): own[k]=p[P[k,0]-48:P[k,0]+48,P[k,1]-48:P[k,1]+48]
def blob(m,at,level):
    lab,_=nd.label(m>=level); k=lab[at]; return lab==k if k else np.zeros_like(m,bool)
print('sharp planes: the mend\'s. %d glints; 50 and 90 %% of area over the sharp plane\'s, same px (of the two together), middle'%len(P))
for word,lev in (('half the sharp top',lambda t:t/2),('3,000 DN',lambda t:3000),('8,000 DN',lambda t:8000)):
    for arm,v in A.items():
        r=[]
        for k,(i,j,_) in enumerate(P):
            s=b3(own[k]); m=b3(v[i-48:i+48,j-48:j+48]); t=s[43:54,43:54].max()
            if t<lev(t)*1.2: continue
            a=blob(s,(48,48),lev(t)); 
            if not a.any(): continue
            z=m[43:54,43:54]; at=np.unravel_index(z.argmax(),z.shape); b=blob(m,(43+at[0],43+at[1]),lev(t))
            r.append((b.sum()/a.sum(),(a&b).sum()/(a|b).sum(),m[a].mean()/s[a].mean(),not b.any()))
        r=np.array(r); print('   over %-18s %-6s n %3d area %.2f %.2f, same px %.2f, light within the sharp glint %.2f of the sharp plane\'s, nothing over the level at %d'%(word,arm,len(r),np.quantile(r[:,0],.5),np.quantile(r[:,0],.9),np.median(r[:,1]),np.median(r[:,2]),r[:,3].sum()),flush=True)
# tiles
K=24; g=lambda a,s:cv2.GaussianBlur(a,(0,0),s); h_,v_=H//K,V//K; cut=lambda a:a[:h_*K,:v_*K].reshape(h_,K,v_,K).mean((1,3),dtype=np.float64)
fine=lambda a:(lambda b:(g(a,.7)-b)/(np.maximum(b,0)+20))(g(a,2.5)); cov=lambda a,b:cut(a*b)-cut(a)*cut(b)
for ref in ('today','mend'):
    F_={k:fine(a) for k,a in A.items()}; vf={k:cov(a,a) for k,a in F_.items()}; best=np.full((h_,v_),-1e9); r=np.zeros((h_,v_)); C={k:np.zeros((h_,v_)) for k in A}; S={k:np.zeros((h_,v_)) for k in A}; last=None; ownq=np.zeros((h_,v_),int)
    for q,p in planes(ref,colour=1):
        f=fine(p); va=cov(f,f)
        if last is not None: c=cov(f,last[0]); m=c>best; best[m]=c[m]; ownq[m]=q; r[m]=(c/np.sqrt(np.maximum(va*last[1],1e-20)))[m]
        else: m=np.ones((h_,v_),bool)
        for k in A: c=cov(F_[k],f); C[k][m]=(c/np.sqrt(np.maximum(va*vf[k],1e-20)))[m]; S[k][m]=(c/np.maximum(va,1e-20))[m]
        last=f,va
    near=cut((nd.distance_transform_edt(A['today']<=6000)<24).astype('f4'))>.5; ok=(r>.6)&(cut(A['today'])>40); ok[:8]=ok[-8:]=False; ok[:,:8]=ok[:,-8:]=False
    bad={k:(C[k]<.5)|(S[k]<.5) for k in A}
    print('tiles against the plane as %s joins it: near glints %d, elsewhere %d'%(ref,(ok&near).sum(),(ok&~near).sum()))
    for k in A: print('   %-6s fail near %d, elsewhere %d; alike, middle, near %.3f elsewhere %.3f'%(k,(bad[k]&ok&near).sum(),(bad[k]&ok&~near).sum(),np.median(C[k][ok&near]),np.median(C[k][ok&~near])))
    print('   cured by the mend %d, new with it %d'%((bad['today']&~bad['mend']&ok).sum(),(~bad['today']&bad['mend']&ok).sum()))
    np.savez(R+'tiles-%s.npz'%ref,ok=ok,near=near,own=ownq,**{'bad_'+k:v for k,v in bad.items()})
print('peak %.2f GB'%guard.peak)
