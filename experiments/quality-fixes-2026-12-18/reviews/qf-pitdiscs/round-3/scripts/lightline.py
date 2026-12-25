"""A second reading of line 1, by blocks of 24 px: the light of a picture against the light of the plane that is sharp THERE (two picks agree within 5, blocks.py), not the brightest of 17 round a 48 px cell's pair.
Told: blocks more than 1.2 times and 3 DN too light, blocks under 1/1.2, and the median of |log ratio| where the form changes the light by over 5 %.   WIN python lightline.py"""
import numpy as np, replay as r, blocks as b
z=np.load(r.G/'out/blocks.npz'); A=np.load(r.G/'out/my-rule.npy')[...,1]; w=r.window(); X,Y=w.where(0,0); ok=b.usable(z)&(np.abs(z['s1']-z['s2'])<=5); e=29 if r.W=='dragonfly' else 13; ok[:e],ok[-e:],ok[:,:e],ok[:,-e:]=[False]*4; own=b.cut(z['refl'].astype(np.float32)); a=b.cut(A); s0,a0=b.judge(np.load(r.G/'out/my-rule.npy')); good=(s0>=.5)&(a0>=.5); P={'today':A}
for n,f in (('Q1','lane/v-Q1.npy'),('Q3','lane/v-Q3.npy'),('cure 2','out/v-c2.npy')):
    if (r.G/f).exists(): P[n]=np.load(r.G/f)[...,1]
print(r.W,'blocks',ok.sum(),'of these flat today',(ok&~good).sum())
for n,v in P.items():
    l=b.cut(v); R=l/np.maximum(own,1); hi=(R>1.2)&(l>own+3); lo=(R<1/1.2)&(l<own-3); t='  %-7s too light %4d (%.2f %%), too dark %4d (%.2f %%)'%(n,(hi&ok).sum(),100*hi[ok].mean(),(lo&ok).sum(),100*lo[ok].mean())
    if n!='today':
        ch=ok&(np.abs(l/np.maximum(a,1)-1)>.05); R0=a/np.maximum(own,1); t+=' | where it moves the light by 5 %% (%d blocks): distance from the sharp plane, today %.3f, now %.3f; too light there today %d, now %d; too dark today %d, now %d; over the sharp plane at 95 %%: today %.2f, now %.2f'%(ch.sum(),np.median(np.abs(np.log(R0[ch]))),np.median(np.abs(np.log(np.maximum(R[ch],.01)))),(((R0>1.2)&(a>own+3))&ch).sum(),(hi&ch).sum(),(((R0<1/1.2)&(a<own-3))&ch).sum(),(lo&ch).sum(),np.quantile(R0[ch],.95),np.quantile(R[ch],.95))
    g=ok&good; t+=' | on blocks good today, median over the plane %.3f'%np.median(R[g]); print(t)
if r.W=='dragonfly':
    for x,y in ((2958,3438),(2949,3504)):
        i,j=(y-Y)//24,(x-X)//24; s=np.s_[i-4:i+5,j-6:j+7]; print('round',x,y,'light over the sharp plane, 24 px blocks: today'); print(np.round((a/np.maximum(own,1))[s],2)); print('Q1'); print(np.round((b.cut(P['Q1'])/np.maximum(own,1))[s],2))
