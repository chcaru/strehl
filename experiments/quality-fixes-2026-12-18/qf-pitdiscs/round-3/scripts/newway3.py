"""The form once more by the window lane's `replay` (bench.replay): its lift, pyramid, weights, haze rule, averaging gate, means and clamp; from here only the factor a plane, the range gate and the differences.
WIN=.. NP=.. python newway3.py <base form> <finished name>. The finish (fin.py) runs on their sums and levels; the greatest held evidence at 8 px is mine."""
import sys, numpy as np, torch, replay as r, cure as c, forms as F
import importlib; B=importlib.import_module('bench.replay')
T=torch.from_numpy; n,fin_=sys.argv[1:3]; w=r.window(); m=B.Merge(w,{'STREHL_PYRAMID_COARSE_EVIDENCE':'relative-contrast'}); a=F.arm(n)
eng=np.load(r.G/'engine-rule.npz')['light']; tot=m.total(m.levels); today=m.shown(m.w,np.clip(tot,m.low,m.high)); off=lambda x,y: 'half within %.5f DN, 99 %% within %.3f, farthest %.2f'%(*np.quantile(np.abs(x-y),(.5,.99)),np.abs(x-y).max())
print(r.W,'their merge against the engine\'s fold:',off(today,eng),flush=True); print(r.W,'my merge against the engine\'s fold:',off(np.load(r.G/'out/my-rule.npy'),eng))
s=F.Run([n]); s.out={n:[T(np.array(x)) for x in m.levels]}
class L:                                                     # a plane's light on the grid of size k, for the relief
    def __init__(q): q.k=None
    def get(q,k,i): return T(B.gaussian(B.lifted(m.w._read(i)[:-1])[r_green],k)[k])
r_green=__import__('light').GREEN; own=L()
for k in range(a['fine']-1,-1,-1):
    R={n:{j:s.picture(n,j) for j in range(k+1,6)}}
    D=0.; most=None                                            # the floor of my replay: where all weights together, in the engine's own units, are under 1e-30, today's level stays
    def f(q,k=k,R=R):
        global most
        x=s.factor(n,q,k,R,own.get(k,q)).numpy(); most=x if most is None else np.maximum(most,x); return m.weights[k][q].astype(np.float64)*x
    lv=m.merged({k:f})[k]; dead=most<a['letin']; print(r.W,2<<k,'px: nobody let in at %.3f of the samples'%dead.mean(),flush=True); s.out[n][k]=T(np.where(dead,m.levels[k],lv))
mean=m.merged(chosen={k:np.zeros(m.shapes[k],np.float32) for k in range(8)}); import fin, json; fin.raw=T(np.array(tot)); fin.L0=[T(np.array(x)) for x in m.levels]; fin.mu=[T(mean[k]) for k in range(8)]
_,out,_,_=fin.make(s.out[n][:a['fine']],{'ev':[[2,2,8]],'worse':[.5,1,0],'gate':[6,12]})
new=m.shown(m.w,np.clip(m.total([x.numpy() for x in out]),m.low,m.high)); np.save(r.G/f'out/v-{fin_}n.npy',new); old=np.load(r.G/f'out/v-{fin_}.npy'); d=np.abs(new-old).max(-1); mv=np.abs(old-today).max(-1)>.5
print(r.W,n,'their way against mine:',off(new,old),'| where the form moves over 0.5 DN: half within %.4f, 99 %% within %.3f; the form moves half of those by %.2f or more'%(*np.quantile(d[mv],(.5,.99)),np.median(np.abs(old-today).max(-1)[mv])))
