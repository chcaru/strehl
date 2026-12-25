"""Which size, and which channels, bring the screen in? Today's levels with single levels, or channel sets, taken from a form."""
import sys, io, contextlib, numpy as np, torch, replay as r, cure as c
with contextlib.redirect_stdout(io.StringIO()): import comb as q
import evaluate as ev
n=sys.argv[1]; L0=torch.load(r.G/'out/levels-rule.pt'); F=torch.load(r.G/f'out/levels-{n}.pt'); D=[i for i in range(12) if i not in (0,4,5)]; S=[0,4,5]
def one(name,L):
    raw,img=c.finish(L); v=r.upright(q.w,img.numpy()); u=r.upright(q.w,raw.numpy()); f=lambda v:100*((q.comb(np.ascontiguousarray(v[...,1]).astype(np.float32))[:q.H,:q.W]/q.L)[q.k]>.03).mean(); print('%-34s screen %.2f %% (before the clamp %.2f) | foreign %.3f %.3f'%(name,f(v),f(u),*ev.foreign(v)),flush=True)
one('today',L0); one(n,F+L0[len(F):])
for k in range(len(F)): one('only %d px from the form'%(2<<k),[F[j] if j==k else L0[j] for j in range(8)])
for k in range(len(F)): one('the form without %d px'%(2<<k),[F[j] if j<len(F) and j!=k else L0[j] for j in range(8)])
def mix(ch): return [L0[j].clone() if j>=len(F) else torch.stack([F[j][i] if i in ch else L0[j][i] for i in range(12)]) for j in range(8)]
one('colour channels only',mix(S)); one('difference channels only',mix(D))
us=torch.load(r.G/'out/means.pt'); w=r.window(); 
Z=[l.clone() for l in L0]
for j in range(8): Z[j][D]=0 if j>4 else us[j][D]
one('today, differences: mean of all to 32 px',Z)
