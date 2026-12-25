"""The NEW weave: px of a glint's halo where a picture holds over 4 % of the light and today's holds under 2 %; and what today held (over 4 %) that is under 2 % now. A glint has it new with 30 px or more. Then: which part makes it.   WIN=scarab NP=182 python weavewhy.py"""
import numpy as np, cv2, replay as r, weave as W, torch, cure as cc
w=r.window(); X,Y=w.where(0,0); c0=W.weave(W.A); H=W.halo; ids=W.ids; cnt=lambda m: np.bincount(W.own[H&m],minlength=W.N+1)[ids]; P={}
def told(n,v):
    c=W.weave(v); a=(c>.04)&(c0<.02); b=(c<.02)&(c0>.04); s=cnt(a)>=30; t=cnt(b)>=30; P[n]=c; print('  %-34s new in %.3f %% of the halo px, on %3d glints (%.1f %%) | gone in %.3f %%, from %3d glints | strength of the new px, middle %.3f'%(n,100*a[H].mean(),s.sum(),100*s.mean(),100*b[H].mean(),t.sum(),np.median(c[H&a]) if (H&a).any() else 0),flush=True); return cnt(a)
print(r.W,'glints',len(ids),'| today over 4 %% in %.2f %% of the halo, middle strength there %.3f'%(100*(c0[H]>.04).mean(),np.median(c0[H&(c0>.04)])))
n1=told('Q1, the lane\'s array',np.load(r.G/'lane/v-Q1.npy')[...,1]); told('Q3',np.load(r.G/'lane/v-Q3.npy')[...,1]); told('U1',np.load(r.G/'lane/v-U1.npy')[...,1]); told('cure 2',np.load(r.G/'out/v-c2.npy')[...,1])
o=np.argsort(-n1)[:10]; print('  the ten with the most new px in Q1 (x, y, px):',[(X+int(np.mean(np.where(W.lab==ids[i])[1])),Y+int(np.mean(np.where(W.lab==ids[i])[0])),int(n1[i])) for i in o])
rng=np.random.default_rng(8); told('CONTROL: today and noise of a plane',W.A+(rng.standard_normal(W.A.shape)*np.sqrt(1.8+.4*np.maximum(W.A,0))).astype('f4')); L=cv2.GaussianBlur(W.A,(0,0),3); told('MUST FAIL: today and a 5 % checker',W.A+.05*L*(W.si*W.sj).astype('f4'))
mu=torch.load(r.G/'out/means.pt')[:5]+torch.load(r.G/'out/means-high.pt'); L0=torch.load(r.G/'out/levels-rule.pt'); F=torch.load(r.G/'out/levels-Q1.pt'); D=[i for i in range(12) if i not in (0,4,5)]; S=[0,4,5]
Q=[(F+L0[len(F):])[j].clone() for j in range(8)]
for j in range(len(F),8): Q[j][D]=mu[j][D]
def one(n,Z): told(n,r.upright(w,cc.finish(Z)[1].numpy())[...,1])
one('Q1 from its levels',Q)
def part(ks,ch,A,B): Z=[x.clone() for x in A]; [Z[k].__setitem__(ch,B[k][ch]) for k in ks]; return Z
one('Q1, light from today',part(range(8),S,Q,L0)); one('Q1, site differences from today',part(range(8),D,Q,L0))
for k in range(5): one('Q1, light of %d px from today'%(2<<k),part([k],S,Q,L0))
one('Q1, site differences: mean of all, 2 px too',part([0],D,Q,mu)); one('Q1, site differences nought',part(range(8),D,Q,[torch.zeros_like(x) for x in Q]))
raw,img=cc.finish(Q); told('Q1 BEFORE the clamp',r.upright(w,raw.numpy())[...,1])
