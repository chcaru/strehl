"""The weave on glints: light that steps up and down from pixel to pixel (rows, columns, or both) in the halo of a glint. A number a glint, and one a picture.
For each of the three patterns of period 2 px: the picture times the pattern's signs, blurred by 2.5 px, over the light there; the greatest of the three. The halo: 2 to 16 px from a glint (green over 6000 DN in today's picture, 12 px or more together).
A glint CARRIES it where over 4 % of the light stands in 30 px or more of its halo, twice what the picture's own slope can feign being out of it by a second difference first.   WIN python weave.py | why"""
import sys, numpy as np, cv2, replay as r
from scipy import ndimage as nd
A=np.load(r.G/'out/my-rule.npy')[...,1]; hot=A>6000; lab,N=nd.label(hot,np.ones((3,3))); sz=nd.sum(hot,lab,range(1,N+1)); keep=1+np.flatnonzero(sz>=12); hot=np.isin(lab,keep); dist,idx=nd.distance_transform_edt(~hot,return_indices=True); own=lab[idx[0],idx[1]]; e=684 if r.W=='dragonfly' else 32; inn=np.zeros(A.shape,bool); inn[e:-e,e:-e]=True; halo=(dist>=2)&(dist<=16)&inn; ids=np.array([i for i in keep if (halo&(own==i)).sum()>=100]); K=np.array([-.25,.5,-.25],np.float32); O=np.ones(1,np.float32); si=(-1.)**np.arange(A.shape[0])[:,None]; sj=(-1.)**np.arange(A.shape[1])[None]
def weave(v):
    v=np.ascontiguousarray(v).astype(np.float32); G=lambda x: np.abs(cv2.GaussianBlur(x.astype(np.float32),(0,0),2.5)); L=np.maximum(cv2.GaussianBlur(v,(0,0),2.5),20)
    return np.maximum.reduce([G(cv2.sepFilter2D(v,-1,O,K)*si),G(cv2.sepFilter2D(v,-1,K,O)*sj),2*G(cv2.sepFilter2D(v,-1,K,K)*si*sj)])/L
def count(v):
    c=weave(v); n=np.bincount(own[halo&(c>.04)],minlength=N+1)[ids]; return c,n>=30
def told(n,v,c0=None):
    c,f=count(v); print('  %-22s carried by %3d of %d glints (%.0f %%); over 4 %% of the light in %.2f %% of the halo px, 99 %% %.3f'%(n,f.sum(),len(ids),100*f.mean(),100*(c[halo]>.04).mean(),np.quantile(c[halo],.99)),flush=True); return c,f
if __name__=='__main__':
    w=r.window(); X,Y=w.where(0,0); print(r.W,'glints %d, halo px %d'%(len(ids),halo.sum()))
    if 'why' not in sys.argv:
        c0,f0=told('today',A); R={n:told(n,np.load(r.G/f'lane/v-{n}.npy')[...,1]) for n in ('Q1','Q3','U1') if (r.G/f'lane/v-{n}.npy').exists()}
        if (r.G/'out/v-c2.npy').exists(): told('cure 2',np.load(r.G/'out/v-c2.npy')[...,1])
        z=np.load(r.G/'out/blocks.npz')['refl']; q=np.pad(z,((0,A.shape[0]-z.shape[0]),(0,A.shape[1]-z.shape[1])),'edge') if z.shape!=A.shape else z; told('sharp plane, by block',q)
        M=sum(np.ascontiguousarray(w.planes[k][...,1]) for k in range(0,len(w.planes),12)); M=M/len(range(0,len(w.planes),12)); told('mean of planes (smooth)',M); lot=np.random.default_rng(4).permutation(ids)[:20]; pl=np.isin(own,lot)&halo
        for a in (.03,.06): _,f=told('PLANTED %.0f %% on 20'%(100*a),M*(1+a*pl*si*sj)); print('      of the 20 planted found',np.isin(ids[f],lot).sum())
        for n in R:
            c,f=R[n]; both=(f&f0).sum(); print('  %s: new on %d, gone from %d, kept %d | median strength (95 %% point of a glint) on the carried: today %.3f, %s %.3f'%(n,(f&~f0).sum(),(f0&~f).sum(),both,np.median([np.quantile(c0[halo&(own==i)],.95) for i in ids[f0]]) if f0.any() else 0,n,np.median([np.quantile(c[halo&(own==i)],.95) for i in ids[f]]) if f.any() else 0))
            g=np.array([np.quantile(c[halo&(own==i)],.95)-np.quantile(c0[halo&(own==i)],.95) for i in ids]); o=np.argsort(-g)[:6]; print('     most new (x, y, today, now):',[(X+int(np.mean(np.where(lab==ids[i])[1])),Y+int(np.mean(np.where(lab==ids[i])[0])),round(float(np.quantile(c0[halo&(own==ids[i])],.95)),3),round(float(np.quantile(c[halo&(own==ids[i])],.95)),3)) for i in o])
    else:
        import torch, cure as cc; L0=torch.load(r.G/'out/levels-rule.pt'); F=torch.load(r.G/'out/levels-Q1.pt'); D=[i for i in range(12) if i not in (0,4,5)]
        def one(n,L): raw,img=cc.finish(L); told(n,r.upright(w,img.numpy())[...,1])
        one('today',L0); one('Q1',F+L0[len(F):])
        for k in range(len(F)): one('only %d px from Q1'%(2<<k),[F[j] if j==k else L0[j] for j in range(8)]); one('Q1 without %d px'%(2<<k),[F[j] if j<len(F) and j!=k else L0[j] for j in range(8)])
        mix=lambda ch:[L0[j].clone() if j>=len(F) else torch.stack([F[j][i] if i in ch else L0[j][i] for i in range(12)]) for j in range(8)]
        one('Q1, light channels only',mix([0,4,5])); one('Q1, site differences only',mix(D))
        Z=[(F+L0[len(F):])[j].clone() for j in range(8)]
        for j in range(8): Z[j][D]=0
        one('Q1, no site differences',Z)
