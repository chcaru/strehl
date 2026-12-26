"""Round 3's shared parts of the review. The author's finished arrays are read only; everything written lies in my own folder."""
import json, os, pathlib, sys
import numpy as np, cv2
from scipy import ndimage as nd
R=pathlib.Path('G:/strehl-work/qf-review-joinblack/r3'); A=pathlib.Path('G:/strehl-work/qf-joinblack/fin'); B=pathlib.Path('G:/strehl-work/tb3-window')
W=pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-joinblack'); sys.path[:0]=[str(W/'scripts'),str(R)]
from hold import Hold, env, memory
H=R/'home'; H.mkdir(exist_ok=True); os.environ.update(BENCH_STORE=str(H),BENCH_HOME=str(H),BENCH_LANE='qf-review-joinblack'); os.environ.setdefault('BENCH_PROGRAM','G:/strehl-work/qf-joinblack/bin/strehl-m12.exe')
for k in ('LOCALAPPDATA','TEMP','TMP'): os.environ[k]='G:/strehl-work/qf-review-joinblack/local'
MASTER={'scarab':'G:/strehl-work/qf-glintring/out/unset-gs/master.tiff','dragonfly':'G:/strehl-work/qf-glintring/out/unset-dfly/master.tiff'}
OWN={'scarab':.5,'dragonfly':0.}
SLUG={'today':'today','today, no layer':'today-layer-off','rule':'rule-alone','rule, no layer':'rule-alone-layer-off','round 2':'round-2','round 2, no layer':'round-2-layer-off','best':'best','best with round 2':'best-with-round-2'}
def head(n): return json.loads((B/'store3'/n/'window.json').read_bytes())
def frame(n):
    X,Y,w,h=(2*v for v in head(n)['rect']); G=2*head(n)['grid'][0]
    return Y,G-w-X,h,w                                                            # upright: x0, y0, width, height
def arm(n,a): return np.rot90(np.load(A/n/(SLUG[a]+'.npy'),mmap_mode='r'))         # upright, rows y, columns x
def seen(n,a,t): return np.load(A/n/'seen'/('%s-%s.npy'%(SLUG[a],t)),mmap_mode='r')
def cut_edge(n,x,y): x0,y0,w,h=frame(n); return min(x-x0,y-y0,x0+w-1-x,y0+h-1-y)
def tones(n): return {'as-developed':OWN[n],'dark':OWN[n]-2.5,'bright':OWN[n]+2.}
def photograph(n):
    import bench, shutil
    e={'renders':[MASTER[n]],'turn':1}
    if n=='scarab': shutil.copyfile('G:/strehl-work/tb3-eye-and-hand/gs/owner-edits.json',H/'scarab-edits.json'); e['settings']=str(H/'scarab-edits.json')
    (H/'stacks.json').write_text(json.dumps({'stacks':{n:e}})); return bench.stack(n)
def drawn(S,x,y,a,box,ev):
    """8 bit picture of `box` (x, y, w, h, upright) of the photograph with the light `a` laid in at x, y."""
    from bench import develop
    def light(p):
        o=p.light.copy(); px,py=p.at; h,w=a.shape[:2]; x0,y0,x1,y1=max(px,x),max(py,y),min(px+o.shape[1],x+w),min(py+o.shape[0],y+h)
        if x0<x1 and y0<y1: o[y0-py:y1-py,x0-px:x1-px]=a[y0-y:y1-y,x0-x:x1-x]
        return o
    return (np.asarray(develop(light,{'exposure':ev},like=S).crop(box))/257).round().astype('u1')
_m={}
def glints(n):
    """Upright x, y, plane of each glint, and the single shot's cut (upright, its middle at 48, 47)."""
    if n not in _m:
        d=np.load(A/n/'measured.npz'); x0,y0,w,h=frame(n); P=d['P']; _m[n]=np.stack([P[:,0]+x0,y0+h-1-P[:,1],P[:,2]],1),np.rot90(d['cuts'],axes=(1,2)),d
    return _m[n]
def shot(n,x,y):
    """The single shot's light at a glint or a line: x, y of its corner, array, plane."""
    P,C,_=glints(n); k=np.hypot(P[:,0]-x,P[:,1]-y).argmin()
    if np.hypot(*(P[k,:2]-(x,y)))<=24: return P[k,0]-48,P[k,1]-47,C[k],int(P[k,2])
    f=B/('fin/first/scarab/shot-%d-%d.npy'%(x,y))
    if n=='scarab' and f.exists(): return max(x-75,frame(n)[0]),max(y-75,frame(n)[1]),np.load(f),-1
    return line_shot(n,'lost glint',x,y)
def line_shot(n,word,x,y):
    for f in (A/n/'part').glob('*.npz'):
        d=np.load(f)
        if 'line '+word in d.files: return x-75,y-75,np.rot90(d['line '+word]),int(f.stem)
def cutout(im,n,x,y,half,z=3):
    x0,y0,w,h=frame(n); x-=x0; y-=y0; p=np.asarray(im[max(y-half,0):y+half,max(x-half,0):x+half]); p=np.pad(p,((max(half-y,0),0),(max(half-x,0),0),(0,0)))
    return np.pad(p,((0,2*half-p.shape[0]),(0,2*half-p.shape[1]),(0,0))).repeat(z,0).repeat(z,1)
