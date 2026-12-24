"""Adds to sites-<subject>.npz the points whose finished detail differs most between the arms (lostsheet.py), up to 400, kept apart by 24 px."""
import sys,numpy as np
G='G:/strehl-work/qf-review-glintring/'
for n in sys.argv[1:]:
    q=dict(np.load(G+'sites-%s.npz'%n)); L=[np.load(G+'%s-%s.npz'%(k,n)) for k in ('lost','new')]
    x=np.concatenate([l['x'] for l in L]); y=np.concatenate([l['y'] for l in L]); d=np.concatenate([l['a']-l['b'] for l in L]); pick=[]
    for i in np.argsort(-d):
        if len(pick)>=400 or d[i]<8: break
        if all(max(abs(x[i]-x[j]),abs(y[i]-y[j]))>24 for j in pick): pick.append(i)
    k=len(pick); far=np.zeros(len(q['x']),bool)
    if 'far' not in q: q['far']=far
    q={'x':np.r_[q['x'],x[pick]],'y':np.r_[q['y'],y[pick]],'drawn':np.r_[q['drawn'],np.zeros(k,bool)],'only_ring':np.r_[q['only_ring'],np.zeros(k,bool)],'only_default':np.r_[q['only_default'],np.zeros(k,bool)],'far':np.r_[q['far'],np.ones(k,bool)]}
    np.savez(G+'sites-%s.npz'%n,**q); print(n,'added',k,'now',len(q['x']))
