"""The review of qf-glintrule: round 3's shared parts (lib3.py) pointed at this lane's five finished arms and at the beetle. The author's arrays are read only."""
import sys, pathlib
R4=pathlib.Path('G:/strehl-work/qf-review-joinblack/r4'); sys.path[:0]=['G:/strehl-work/qf-review-joinblack/r3','G:/strehl-work/qf-review-joinblack/r2']
import lib3
from lib3 import *
GR=pathlib.Path('G:/strehl-work/qf-glintrule/fin'); lib3.A=GR; J=pathlib.Path('G:/strehl-work/qf-joinblack/fin')
lib3.MASTER['beetle']='G:/strehl-work/qf-pitfloor/masters/be-off/master.tiff'; lib3.OWN['beetle']=0.
ARMS=('today','today, guard','rule','rule, guard','rule, no layer'); REF='today, no layer'
lib3.SLUG.clear(); lib3.SLUG.update({a:a.replace(', ','-').replace(' ','-') for a in (*ARMS,REF)})
_g={}
def glints(n):
    if n not in _g:
        x0,y0,w,h=frame(n); d=np.load(GR/n/'glints.npz' if n=='beetle' else J/n/'measured.npz'); P=d['P']
        P=np.stack([P[:,0]+x0,y0+h-1-P[:,1],P[:,2]],1); _g[n]=P,np.rot90(d['cuts'],axes=(1,2)),d
    return _g[n]
lib3.glints=glints
def cut(n,x,y):
    """The author's finished single shot round a place, or the nearest glint's; its corner and plane."""
    f=GR/n/'cuts'/('%d-%d.npz'%(x,y))
    if f.exists(): d=np.load(f); return x-75,y-75,d['cut'],int(d['plane'])
    P,C,_=glints(n); k=np.hypot(P[:,0]-x,P[:,1]-y).argmin(); return int(P[k,0])-48,int(P[k,1])-47,np.ascontiguousarray(C[k]),int(P[k,2])
