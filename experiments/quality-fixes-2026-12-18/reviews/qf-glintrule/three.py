"""B, the three lines the author names: their share of the sharp planes' own structure in every arm, by thin.py's measure without its limits (strength, length, area).   python -B three.py"""
from lib4 import *
G=lambda a,o:nd.gaussian_filter(a,1.2,order=o)
n='dragonfly'; z=np.load(R4/('thin-%s.npz'%n)); x0,y0,W_,H_=frame(n)
top=[np.percentile(z['S'][i][150:-150,150:-150],90) for i in (0,1)]
for x,y,i,r in ((1844,5569,0,14),(2727,2656,0,14),(2745,2831,1,14),(3155,4707,0,14),(1820,5552,0,14)):
    s=np.s_[y-y0-40:y-y0+41,x-x0-40:x-x0+41]; S,T,Q=(z[k][i][s].astype('f4') for k in 'STQ'); c=np.s_[40-r:40+r+1,40-r:40+r+1]; m=np.zeros(S.shape,bool); m[c]=S[c]>=np.percentile(S[c],85); o=[]
    for a in (*ARMS,REF):
        v=np.sqrt(np.maximum(np.ascontiguousarray(arm(n,a)[s][...,1]).astype('f4'),0)+2e-4); A,B2,C=G(v,(0,2)),G(v,(2,0)),G(v,(1,1)); co,si=np.cos(T),np.sin(T); q=(-1,1)[i]*(A*co*co+B2*si*si+2*C*co*si); o.append((q[m]).sum()/S[m].sum())
    p,k=np.unique(Q[m].astype(int),return_counts=True); print('%d,%d %s: strength %.2f of the limit; planes %s; share:'%(x,y,('lit','dark')[i],np.median(S[m])/top[i],dict(sorted(zip(p.tolist(),k.tolist()),key=lambda t:-t[1])[:4])),', '.join('%s %.2f'%t for t in zip((*ARMS,REF),o)))
