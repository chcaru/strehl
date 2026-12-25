"""Where the form has light no plane near the sharp one has, and today has not (evaluate.foreign), and what the plane it came from shows."""
import numpy as np, cv2, sys, replay as r, evaluate as e, blocks as b, crops
from scipy import ndimage as nd
z=e.get(); w=r.window(); X,Y=w.where(0,0); a=np.load(r.G/'out/my-rule.npy')[...,1]; v=np.load(r.G/'out/v-Q1.npy')[...,1]; G=lambda q: b.Gs(np.ascontiguousarray(q).astype(np.float32),1.5); lim=np.maximum(1.2*z['top'],z['top']+3)
ga,gv=G(a),G(v); fa=(ga>lim)&z['skin']; fv=(gv>lim)&z['skin']; new=fv&~fa; gone=fa&~fv; print('today %d px, form %d, new %d, gone %d'%(fa.sum(),fv.sum(),new.sum(),gone.sum())); print('how far over the limit, median: today %.2f, new %.2f; form over today at new px, median %.1f %% (%.1f DN), 95 %% %.1f %%'%(np.median((ga/lim)[fa]),np.median((gv/lim)[new]),100*np.median((gv/ga-1)[new]),np.median((gv-ga)[new]),100*np.quantile((gv/ga-1)[new],.95)))
for t in (1.1,1.25,1.5,2): print('  over the limit times %.2f: today %.3f %% form %.3f %%'%(t,100*(ga>t*lim)[z['skin']].mean(),100*(gv>t*lim)[z['skin']].mean()))
lab,n=nd.label(nd.binary_dilation(new,iterations=4)); s=nd.sum(new,lab,range(1,n+1)); P=[]
for i in np.argsort(-s)[:200]:
    y,x=map(int,nd.center_of_mass(new,lab,i+1)); p=(x+X,y+Y)
    if all(np.hypot(p[0]-q[0],p[1]-q[1])>120 for q in P): P.append(p); K=z['pair'][y//48,x//48]; print(p,'px',int(s[i]),'sharp pair of its cell',K,'the form there %.0f today %.0f limit %.0f'%(gv[y,x],ga[y,x],lim[y,x]))
    if len(P)==6: break
print('share of new px in the largest 5 clumps %.2f of %d clumps'%(np.sort(s)[-5:].sum()/s.sum(),n))
crops.sheet([(x,y,[int(z['pair'][(y-Y)//48,(x-X)//48])]) for x,y in P[:3]],'../crops3/fly-foreign.png',('my-rule','v-Q1'),big=4)
