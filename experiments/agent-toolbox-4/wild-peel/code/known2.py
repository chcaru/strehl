"""Known answer at several gaps: python known2.py shift ...  (PH = height of the patch)"""
import sys;sys.path.insert(0,'code')
import known as k,time,numpy as np,json,os; from peel2 import peel
fn='out/known2.json'; res=json.load(open(fn)) if os.path.exists(fn) else {}
for s in map(int,sys.argv[1:]):
    n=151-s; S=[x[:n]+y[s:s+n] for x,y in zip(k.A,k.B)]; zu=k.zu0-s; gap=float(np.median(zu-k.zl0)); t=time.time()
    U,L,tu,tl,rs=peel(S,np.arange(n),zu,k.zl0,k.one,k.one,k.blur); St=k.stacker(S); fu,fl=k.at(S[0],zu),k.at(S[0],k.zl0); r=dict(gap=gap,span=[float(v) for v in np.percentile(zu-k.zl0,[2,98])])
    for nm,x,tr,ot in (('peel upper',U,k.TU,k.TL),('focus alone upper',fu,k.TU,k.TL),('stacker upper',St,k.TU,k.TL),('peel lower',L,k.TL,k.TU),('focus alone lower',fl,k.TL,k.TU),('stacker lower',St,k.TL,k.TU)):
        r[nm]=k.score(x,tr,ot); print('gap %.0f'%gap,nm.ljust(18),'like',' '.join('%.2f'%v[0] for v in r[nm]),'| other',' '.join('%+.2f'%v[1] for v in r[nm]),flush=True)
    np.savez('out/known2-%d.npz'%s,U=U,L=L,St=St,fu=fu,fl=fl,TU=k.TU,TL=k.TL); res[str(s)]=r; json.dump(res,open(fn,'w'),indent=1); print('%.0f s'%(time.time()-t),flush=True)
