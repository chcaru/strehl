from pair import *; from pairlines import torn, k, v
P=Pair('scarab'); m=P.s.mean
def told(n,L): t=P.total(L); a=torch.minimum(torch.maximum(t,P.s.low),P.s.high); p=P.s.upright(a).numpy() if hasattr(a,'x') else P.s.upright(a); print('%-34s torn %.3f'%(n,100*torn(np.asarray(p))[k].mean()),flush=True)
f=P.form('r1'); L=P.mix(P.s.level,f['new'],f['m']); C=P.calm(L,m)
told('fo-like',C)
M=[x.clone() for x in C]; M[0][D]=m[0][D]; told('all differences the mean',M)
for j in range(4):
    M=[x.clone() for x in C]; M[j][[0,4,5]]=P.s.level[j][[0,4,5]]; told('light at %d px from today'%(2<<j),M)
E=[x.clone() for x in P.s.level]; told('today, differences calmed',P.calm(E,m))
E[0][D]=C[0][D]; told('today, light; form differences',E)
