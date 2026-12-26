"""D. A sample of the author's table by other measures, all five arms. Linear light, no display.
Glints (all of the subject's list, 20 px or more inside): the core is the px of the SHOT at half its peak or more, joined to the peak. Kept: the arm's green over those px over the shot's. Colour: red, green and blue of the core as shares of their sum, the largest share's distance from the shot's, x 255; gone red: the red share over 0.12 above the shot's.
Lines: slope of the arm's fine detail on the shot's within 12 px (1.5 to 4 px), as round 3's lines.py; the shot moved by whole px onto `rule, no layer`.
Must fail: today with the cores cut to half, and today with the red of the cores doubled.    python -B table4.py"""
from lib4 import *
from mine import guard
guard(6); out={}
for n in ('scarab','dragonfly','beetle'):
    P,C,_=glints(n); x0,y0,w,h=frame(n); K=[k for k in range(len(P)) if 20<P[k,0]-x0<w-20 and 20<P[k,1]-y0<h-20 and C[k].any()]; core=[]
    for k in K:
        g=C[k][29:66,30:67,1]; m=g[12:25,12:25]; j,i=np.unravel_index(m.argmax(),m.shape); lab,_=nd.label(g>=m.max()/2); core.append(lab==lab[j+12,i+12])
    s=np.array([C[k][29:66,30:67][c].mean(0) for k,c in zip(K,core)]); print(n,len(K),'glints, core %.0f px at the middle'%np.median([c.sum() for c in core]),flush=True)
    for a in (*ARMS,REF,'made: half','made: red'):
        v=arm(n,'today' if a[:4]=='made' else a); m=np.array([np.asarray(v[P[k,1]-y0-18:P[k,1]-y0+19,P[k,0]-x0-18:P[k,0]-x0+19])[c].mean(0) for k,c in zip(K,core)]).astype('f8')
        if a=='made: half': m*=.5
        if a=='made: red': m[:,0]*=2
        r=m[:,1]/s[:,1]; q=m/m.sum(1,keepdims=True)-s/s.sum(1,keepdims=True); e=255*np.abs(q).max(1); red=q[:,0]>.12; out[n+'|'+a]=dict(kept=r.tolist(),red=[(int(P[k,0]),int(P[k,1]),round(float(z),2)) for k,z,u in zip(K,q[:,0],red) if u])
        print('  %-16s kept %.2f at the middle, lowest twentieth %.2f, under 0.7: %3d | colour off by %.0f, over 25 at %d | gone red %d'%(a,np.median(r),np.quantile(r,.05),(r<.7).sum(),np.median(e),(e>25).sum(),red.sum()),flush=True)
part=lambda g: nd.gaussian_filter(g,1.5)-nd.gaussian_filter(g,4)
for n,word,x,y,c in (('dragonfly','hair',1820,5552,1),('dragonfly','ridge',3155,4707,1),('dragonfly','gold glint',3332,4087,1),('beetle','lit edge',5294,3247,1),('beetle','lit edge 2',4671,3003,1),('beetle','blue line',4925,3714,2)):
    X,Y,S,k=cut(n,x,y); h,w=S.shape[:2]; x0,y0,_,_=frame(n); S=part(np.asarray(S[...,c],'f8')); V={a:part(np.asarray(arm(n,a)[Y-y0:Y-y0+h,X-x0:X-x0+w,c],'f8')) for a in (*ARMS,REF)}; yy,xx=np.mgrid[:h,:w]; z=np.s_[20:-20,20:-20]
    dy,dx=max((float((np.roll(S,(j,i),(0,1))*V['rule, no layer'])[z].sum()),j,i) for j in range(-3,4) for i in range(-3,4))[1:]; S=np.roll(S,(dy,dx),(0,1)); d=np.hypot(xx-(x-X),yy-(y-Y))<=12
    print('%s %s %d,%d, moved %d,%d: '%(n,word,x,y,dx,dy)+', '.join('%s %.2f'%(a,(S[d]*v[d]).sum()/(S[d]**2).sum()) for a,v in V.items()))
json.dump(out,open('table4.json','w')); a=set(map(tuple,(p[:2] for p in out['dragonfly|rule, no layer']['red']))); b=set(map(tuple,(p[:2] for p in out['dragonfly|rule, guard']['red']))); print('dragonfly red without the layer and not with it:',len(a-b),sorted(a-b)[:40]); print('peak GB %.1f'%guard.peak)
