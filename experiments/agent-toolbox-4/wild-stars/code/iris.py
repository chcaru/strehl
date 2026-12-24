"""python iris.py : is a defocused glint one colour over its disc? Each point of the disc is another direction out of the glint. Two ways: strong stars, both sides of focus: a true angular colour is mirrored through the middle, a colour error of the lens is shared by all stars"""
import numpy as np
for n in ('scarab','beetle'):
    d=np.load(f'../m/{n}-stars.npz'); P,N=d['P'].astype(float),int(d['N']); h=P.shape[-1]//2; yy,xx=np.mgrid[-h:h+1,-h:h+1]; rad=np.hypot(yy,xx); R=[]
    for p in P:
        r=[]
        for k in (N-9,N+9):
            q=p[:,k]; bg=np.median(q[:,(rad>h-3)&(rad<h)],1); q=q-bg[:,None,None]; g=q.mean(0); g=np.where(rad<h-4,np.maximum(g,0),0); cy,cx=(g*yy).sum()/g.sum(),(g*xx).sum()/g.sum(); D=(g>.25*np.percentile(g[rad<h-4],98)); v=[]
            for s in ((yy-cy)>0,(xx-cx)>0):
                a,b=[q[:,D&m].sum(1) for m in (s,~s)]; f=lambda t:np.log(np.maximum(t[2],1)/np.maximum(t[1],1)); v.append(f(a)-f(b))
            r+=v
        R.append(r)
    R=np.array(R); ok=np.isfinite(R).all(1)&(abs(R)<2).all(1); R=R[ok]; 
    for a,nm in ((0,'rows'),(1,'columns')):
        u,v=R[:,a],R[:,a+2]; print(n,nm,len(R),'median before, after focus',np.median(u).round(3),np.median(v).round(3),'corr of the two sides (a true angle colour: negative)',np.corrcoef(u-np.median(u),v-np.median(v))[0,1].round(2),'spread',u.std().round(2))
