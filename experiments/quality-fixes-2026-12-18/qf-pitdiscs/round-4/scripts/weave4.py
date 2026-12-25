"""The reviewer's new weave (weavewhy.py, its `told`, word for word), for the names given.   WIN NP python weave4.py <v-name> ..."""
import sys, numpy as np, replay as r; sys.path.insert(0,'rev'); a=sys.argv[1:]; sys.argv=['x']; import weave as W
c0=W.weave(W.A); H=W.halo; ids=W.ids; cnt=lambda m: np.bincount(W.own[H&m],minlength=W.N+1)[ids]
print(r.W,'glints',len(ids),'| today over 4 %% in %.2f %% of the halo'%(100*(c0[H]>.04).mean()))
for n in a:
    c=W.weave(np.load(r.G/f'out/{n}.npy')[...,1]); x=(c>.04)&(c0<.02); b=(c<.02)&(c0>.04); s=cnt(x)>=30; t=cnt(b)>=30; print('  %-10s weave new in %.3f %% of the halo px, on %3d glints (%.1f %%) | gone in %.3f %%, from %3d | over 4 %% in %.2f %%'%(n,100*x[H].mean(),s.sum(),100*s.mean(),100*b[H].mean(),t.sum(),100*(c[H]>.04).mean()),flush=True)
