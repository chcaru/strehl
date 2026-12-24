"""The same test with the blur measured elsewhere, and with both surfaces misplaced by two planes."""
import sys;sys.path.insert(0,'code')
import known as k,numpy as np,json; from peel2 import peel; from blurtable import Measured
s=13;n=151-s;S=[x[:n]+y[s:s+n] for x,y in zip(k.A,k.B)];zu=k.zu0-s;R={}
for nm,b,e in (('blur from elsewhere',Measured('out/blur-elsewhere.npz'),0),('surfaces 2 planes off',k.blur,2),('surfaces 4 planes off',k.blur,4)):
    U,L,*_=peel(S,np.arange(n),zu+e,k.zl0-e,k.one,k.one,b); R[nm]=dict(upper=k.score(U,k.TU,k.TL),lower=k.score(L,k.TL,k.TU))
    for q in R[nm]: print(nm,q,'like',' '.join('%.2f'%v[0] for v in R[nm][q]),'| other',' '.join('%+.2f'%v[1] for v in R[nm][q]),flush=True)
json.dump(R,open('out/known3.json','w'))
