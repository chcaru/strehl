"""The two kept windows and their two folds, read plane by plane, in the sensor's own direction. `up` turns a cut upright; upright x = 3584 + row, y = 3916 + (width - 1 - column)."""
import json, pathlib
import numpy as np
W={'today':pathlib.Path('G:/strehl-work/qf-pitfit/judge/store/scarab'),'mend':pathlib.Path('G:/strehl-work/qf-joinblack/judge/store/scarab-long')}
F={'today':pathlib.Path('G:/strehl-work/qf-joinblack/folds/scarab'),'mend':pathlib.Path('G:/strehl-work/qf-joinblack/folds/scarab-long')}
SITES=json.load(open(F['today']/'fold.json'))['sites']
HEAD={k:json.load(open(v/'window.json')) for k,v in W.items()}
_,_,w,h=HEAD['today']['rect']; N=w*h
def planes(arm,only=None,colour=None):
    with open(W[arm]/'planes.bin','rb') as f:
        for fr in HEAD[arm]['frames']:
            if only is not None and fr['plane'] not in only: continue
            out=np.empty((2*h,2*w) if colour is not None else (2*h,2*w,3),'<f4')
            for (dx,dy,c),(at,listed,_) in zip(SITES,fr['blocks'][:12]):
                if colour is not None and c!=colour: continue
                f.seek(at)
                if listed>N: v=np.frombuffer(f.read(4*N),'<f4')
                else:
                    b=f.read(2*N+8*listed); v=np.frombuffer(b,'<u2',N).astype('<f4'); v[np.frombuffer(b,'<u4',listed,2*N)]=np.frombuffer(b,'<f4',listed,2*N+4*listed)
                if colour is None: out[dy::2,dx::2,c]=v.reshape(h,w)
                else: out[dy::2,dx::2]=v.reshape(h,w)
            yield fr['plane'],out
def fold(arm):
    a=json.load(open(F[arm]/'fold.json')); W_,H_=a['size']
    v=np.fromfile(F[arm]/'light-card.f32','<f4').reshape(-1,H_,W_); out=np.empty((2*H_,2*W_,3),'<f4')
    for p,(dx,dy,c) in zip(v,a['sites']): out[dy::2,dx::2,c]=p
    return out
def upright(row,col): return 3584+row, 3916+(2*w-1-col)

J=pathlib.Path('G:/strehl-work/qf-joinblack')
W['two'],F['two']=J/'judge/store/scarab-colour',J/'folds/scarab-colour'; F['two-cpu']=J/'folds/scarab-colour-proc'
HEAD['two']=json.load(open(W['two']/'window.json'))
assert HEAD['two']['rect']==HEAD['today']['rect']
