"""What of the finest size brings the new weave and the torn rims: after round 4's last steps, one change at a time within the form's place."""
import sys; NM=sys.argv[1:]; sys.argv=['x','scarab']
from pairlines import *; from pair import *
P=Pair('scarab'); s=P.s; M=s.mean; M4=[0,4,5]; own=None
def both(p):
    c=v.weave(p[...,1]); new=(c>.04)&(c0<.02); f=np.bincount(v.own[v.halo&new],minlength=v.N+1)[v.ids]>=30; return f.sum(),100*torn(p)[k].mean()
def told(n,L): t=P.total(L); a=torch.minimum(torch.maximum(t,s.low),s.high); print('%-46s J %3d  K %.3f'%((n,)+both(s.upright(a))),flush=True)
m=P.place(s.level); base=P.mix(s.level,P.cure['new'],m); told('cure alone',P.calm(base,M))
for n in NM:
    f=P.form(n); mf=f['m']; L=P.calm(P.mix(base,f['new'],mf),M); told(n,L)
    def ch(w,fn): C=[x.clone() for x in L]; new=fn(C); C[0][D]=L[0][D]+mf[None]*(new-L[0][D]); told('  '+w,C)
    d=lambda C:C[0][D]-M[0][D]
    ch('differences: the mean',lambda C:M[0][D]); ch('differences halved',lambda C:M[0][D]+.5*d(C)); ch('differences three quarters',lambda C:M[0][D]+.75*d(C))
    lum=[ [0,1,2],[0,1,2],[0,1,2] ]
    slot={c:[D.index(x) for x in S[1:]] for c,S in enumerate(B.SLOTS)}
    # each colour's light at the sample: the sum of its light channel over all sizes
    a=P.s.collapse(L)[M4].clamp(min=0)
    for lim in (.1,.2,.35):
        def f2(C):
            x=C[0][D].clone()
            for c in range(3): x[slot[c]]=torch.maximum(torch.minimum(x[slot[c]],lim*(a[c]+20)),-lim*(a[c]+20))
            return x
        ch('differences at most %.2f of their light'%lim,f2)
    q=torch.zeros(3,*P.sh[0])
