"""The glints where the final form holds weave that today does not (weave4.py's count): where, what the sharpest plane there holds in the same px, and how light the skin is.   WIN NP python weavewhere.py <v-name> [sheet file]"""
import sys, numpy as np, replay as r; sys.path.insert(0,'rev'); a=sys.argv[1:]; sys.argv=['x']; import weave as W, crops as k
z=np.load(r.G/'out/blocks.npz'); v=np.load(r.G/f'out/{a[0]}.npy')[...,1]; c0,c,s=W.weave(W.A),W.weave(v),W.weave(z['refl']); H=W.halo; x=(c>.04)&(c0<.02)&H; cnt=np.bincount(W.own[x],minlength=W.N+1); w=r.window(); X,Y=w.where(0,0); P=[]
for g in np.argsort(-cnt)[:20]:
    if cnt[g]<30: break
    m=x&(W.own==g); i,j=np.nonzero(m); ci,cj=int(np.median(i)),int(np.median(j)); pl=int(np.median(z['s2'][np.clip(i//24,0,z['s2'].shape[0]-1),np.clip(j//24,0,z['s2'].shape[1]-1)])); P.append((X+cj,Y+ci,[pl])); print('%s at %d,%d: %d px; weave there: today %.3f, form %.3f, sharp plane (two picks) %.3f; light %.0f DN'%(r.W,X+cj,Y+ci,cnt[g],np.median(c0[m]),np.median(c[m]),np.median(s[m]),np.median(v[m])))
if len(a)>1: k.sheet(P[:5],a[1],('my-rule','v-old3',a[0]),h=28,big=6)
