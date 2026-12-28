import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(4)
"""The reader's kept folds asked with the light of each colour: the sound renders and restorations, those that lack a switch, tints, and what the page says is not seen."""
import pathlib, numpy as np, cv2
from unittest import mock
from card import *
from bench import lies_on
L=sys.modules['bench.lies_on']; O=pathlib.Path(W+'tb-review-masters/out'); tally={}
def ask(a,w,g):
    with mock.patch.object(L,'cut',lambda f,w: np.ascontiguousarray(a,np.float32)), mock.patch.object(L,'file_of',lambda m:m): return lies_on('x',w,folds=g)
def folds(n,k):
    g={p.stem.split(f'{n}-{k}-')[1]:np.load(p) for p in sorted(O.glob(f'{n}-{k}-with*.npy'))}; return {a:g[a] for a in sorted(g,key=lambda a:a!='with_all')}
for n in WIN:
    w=opened(n); G={k:folds(n,k) for k in 'NCT'}; m={k:L.cut(f,w) for k,f in (('N',N),('C',C),('T',T))}; b=L.blur
    cases=[(f'right: {k}',m[k],k) for k in 'NCT']+[(f'right: {p.stem[15:]}',np.load(p),'N') for p in sorted(O.glob(f'{n}-other-*-right.npy'))]+[(f'lift missing: {p.stem[15:]}',np.load(p),'N') for p in sorted(O.glob(f'{n}-other-*-lift_missing.npy'))]
    for k in 'NC':
        cases+=[(f'{k} {c} {g}',m[k]*np.float32([g if c=='red' else 1,1,g if c=='blue' else 1]),k) for c in('red','blue') for g in(.97,.98,.99,.995,1.005,1.01,1.02,1.03)]
        cases+=[(f'{k} sharpened {p}',m[k]+p*(m[k]-b(m[k],1.1)),k) for p in(.03,.1,.15)]+[(f'{k} blurred {s}',cv2.GaussianBlur(m[k],(5,5),s),k) for s in(.3,.4)]
    d=cv2.blur(m['N'][...,1],(300,300))[150:-150,150:-150]; i,j=np.unravel_index(d.argmin(),d.shape); a=m['N'].copy(); a[i:i+300,j:j+300]=m['C'][i:i+300,j:j+300]; cases.append(('darkest 300 px of the cure',a,'N'))
    for name,v,k in cases:
        q=ask(v,w,G[k]); tally.setdefault(name,[]).append(f'{q.holds}:{q.kind}')
        if name.startswith('right'): print(n,name,q.holds,q.kind,*(round(q.figures[c],4) for c in('light','red','blue')),flush=True)
for k,v in tally.items(): print(f'{k:<36}',' | '.join(v))
