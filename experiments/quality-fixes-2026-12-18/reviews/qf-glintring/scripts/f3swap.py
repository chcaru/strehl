"""The author's own F3 program (measure.py, unchanged) fed with the review's four-shot planes: all sites, then only sites with no other core within 14 px.
    python f3swap.py <subject>"""
import sys,json,pathlib,importlib.util,numpy as np
from scipy import ndimage as nd
from paste import G,R,grown_core
sys.path.insert(0,'C:/strehl-scratch/impl/wt/qf-glintring/experiments/quality-fixes-2026-12-18/qf-glintring'); sys.dont_write_bytecode=True
import measure
n=sys.argv[1]; s=json.load(open('subjects.json'))[n]; z=dict(np.load(G/('truth-%s.npz'%n))); g=grown_core(s)
T=G/'f3swap'; (T/'scan').mkdir(parents=True,exist_ok=True); measure.G=T
lone=[]
for x,y in zip(z['x'],z['y']):
    l,_=nd.label(g[y-R:y+R+1,x-R:x+R+1],np.ones((3,3))); c=l[R-2:R+3,R-2:R+3].max(); d=nd.distance_transform_edt(l!=c) if c else None
    lone.append(bool(c) and not ((l>0)&(l!=c)&(d<14)).any())
lone=np.array(lone)
for nm,k in (('all',np.ones(len(lone),bool)),('lone',lone)):
    if k.sum()<30: continue
    np.savez(T/'scan'/('%s-%s.npz'%(n,nm)),x=z['x'][k],y=z['y'][k],plane=z['plane'][k],last=z['last'],crop=z['crop'][k],after=z['after'][k],peak=np.zeros(k.sum()),counts=np.array([k.sum()]))
    json.dump(dict(dump=s['dump'],arms={a:s[a] for a in ('default','ring')}),open(T/'scan'/('%s-%s.json'%(n,nm)),'w'))
    measure.main('%s-%s'%(n,nm))
    (T/'scan'/('%s-%s.npz'%(n,nm))).unlink()
