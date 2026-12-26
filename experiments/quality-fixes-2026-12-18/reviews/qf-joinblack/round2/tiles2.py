"""Claim 6: the tiles of round 1 again with round 2 in (shape.py, second half), against the planes as each of two joins gives them.
    python -B tiles2.py"""
import cv2
from scipy import ndimage as nd
from mine import *
from win import *
guard()
A={k:fold(k)[...,1] for k in ('today','mend','two')}; H,V=A['today'].shape; R='G:/strehl-work/qf-review-joinblack/r2/'
# tiles
K=24; g=lambda a,s:cv2.GaussianBlur(a,(0,0),s); h_,v_=H//K,V//K; cut=lambda a:a[:h_*K,:v_*K].reshape(h_,K,v_,K).mean((1,3),dtype=np.float64)
fine=lambda a:(lambda b:(g(a,.7)-b)/(np.maximum(b,0)+20))(g(a,2.5)); cov=lambda a,b:cut(a*b)-cut(a)*cut(b)
for ref in ('mend','two'):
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
    print('   round 2 against today: cured %d, new %d; against round 1: cured %d, new %d'%((bad['today']&~bad['two']&ok).sum(),(~bad['today']&bad['two']&ok).sum(),(bad['mend']&~bad['two']&ok).sum(),(~bad['mend']&bad['two']&ok).sum()))
    new=np.argwhere(~bad['today']&bad['two']&ok); print('   new ones, upright:',[tuple(map(int,upright(i*K+12,j*K+12))) for i,j in new][:20])
    np.savez(R+'tiles-%s.npz'%ref,ok=ok,near=near,own=ownq,**{'bad_'+k:v for k,v in bad.items()})
print('peak %.2f GB'%guard.peak)
