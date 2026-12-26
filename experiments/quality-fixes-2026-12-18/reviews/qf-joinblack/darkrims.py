"""Question 8, the small dark rims, and what the mend does to the tops of glints in the fold.   python -B darkrims.py
A px of a fold is `under every plane` where its green lies under the least of all 182 planes there less 4 noises: no shot holds it, so the fold's own bands made it."""
import cv2
from mine import *
from win import *
from blind import show
guard()
R='G:/strehl-work/qf-review-joinblack/'; A={k:fold(k) for k in ('today','mend')}; H,V=A['today'].shape[:2]; b3=lambda g:cv2.blur(np.ascontiguousarray(g),(3,3))
P=np.load(R+'glints-mend.npy'); r=[]
for i,j,_ in P: r.append([b3(A[k][i-20:i+20,j-20:j+20,1])[12:28,12:28].max() for k in ('today','mend')]+[np.maximum(A[k][i-20:i+20,j-20:j+20,1],0).sum() for k in ('today','mend')])
r=np.array(r); q=r[:,1]/r[:,0]; print('tops of %d glints in the fold, mend over today: 5 25 50 75 95 %% %s; under 0.9 at %d, over 1.1 at %d; light in 40 px, summed: middle %.3f'%(len(r),np.quantile(q,(.05,.25,.5,.75,.95)).round(2).tolist(),(q<.9).sum(),(q>1.1).sum(),np.median(r[:,3]/r[:,2])))
lo=[None,None]; 
for a,arm in enumerate(('today','mend')):
    least=np.full((H,V),1e9,'f4')
    for _,p in planes(arm,colour=1): np.minimum(least,p,out=least)
    lo[a]=least; g=A[arm][...,1]; u=g<least-4*noise(least); e=np.s_[200:-200,200:-200]
    print('%-6s px of the fold under every plane: %d; of them under half the least %d; by the light of the least there, middle %.0f DN'%(arm,u[e].sum(),(u&(g<least/2))[e].sum(),np.median(least[e][u[e]]) if u[e].any() else 0),flush=True)
rows=[]
for x,y in ((4484,5320),(4488,4715),(4193,4281),(4629,5216)):
    a=x-3584; b=2*w-1-(y-3916); s=np.s_[a-40:a+40,b-40:b+40]
    best=0
    for q_,p in planes('mend'):
        f=np.log(np.maximum(p[s][...,1],0)+30); z=((f-cv2.GaussianBlur(f,(0,0),3))**2).mean()
        if z>best: best=z; sharp=p[s].copy(); qb=q_
    gain=.8/max(np.percentile(np.maximum(A['today'][s]@np.array([[18.3,-2.05,-.32],[-2.16,11.12,-2.68],[-3.46,-8.2,24.77]])*1e-5,0),85),.004)
    u=(A['mend'][s][...,1]<lo[1][s]-4*noise(lo[1][s])); print((x,y),'sharp plane',qb,'px under every plane in the mend\'s fold',u.sum(),'in today\'s',(A['today'][s][...,1]<lo[0][s]-4*noise(lo[0][s])).sum())
    mark=show(A['mend'][s],gain); mark[u]=(255,0,255)
    rows.append(np.hstack([np.rot90(v).repeat(5,0).repeat(5,1) for v in (show(sharp,gain),show(A['today'][s],gain),show(A['mend'][s],gain),mark)]))
cv2.imwrite(R+'eye/rims.png',np.vstack(rows)[...,::-1]); print('peak %.2f'%guard.peak)
