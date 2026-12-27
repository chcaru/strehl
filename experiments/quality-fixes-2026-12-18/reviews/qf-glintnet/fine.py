"""Is fine drawing harmed? python fine.py <window>
Cells of 16 px. The reference is what two planes that follow each other share (their mean), in detail finer than 1 px sigma, where the two agree by 0.6 or more: noise is not shared.
Per cell and colour: likeness (correlation) and strength (slope) of the merge before and after. Cells that glints' own light over white touches are told apart."""
import sys; sys.argv[0]='x'
from held import *
hp=lambda v:v-cv2.GaussianBlur(v,(0,0),1.0)
for n in sys.argv[1:]:
    w=opened(n); X,Y=w.where(0,0); a,b=(np.load(R/'folds'/f'{n}-{k}-card-mine.npy') for k in ('off','whole')); H,W=(v//16 for v in a.shape[:2])
    cell=lambda v:v[:H*16,:W*16].reshape(H,16,W,16,3).transpose(0,2,4,1,3).reshape(H,W,3,256)
    A,B=cell(hp(a)),cell(hp(b)); nrm=lambda q:np.sqrt((q*q).sum(-1)); NA,NB=nrm(A),nrm(B)
    best=np.zeros((H,W,3),'f4'); out=np.zeros((4,H,W,3),'f4'); pl=np.zeros((H,W,3),'i2'); hot=np.zeros((H,W),bool); near=np.zeros(a.shape[:2],bool); last=None
    for k in range(len(w.frames)):
        p=np.asarray(w.planes[k],'f4'); near|=p.max(-1)>15360; c=cell(hp(p)); v=np.asarray(w.variance[k],'f4'); v=np.repeat(np.repeat(v,2,0),2,1)[:H*16,:W*16] if v.shape[0]*2==p.shape[0] else v[:H*16,:W*16]
        v=v.reshape(H,16,W,16).mean((1,3))[...,None]
        if last is not None:
            ag=(c*last).sum(-1); e=np.maximum(ag,0)/256; na=nrm(c)*nrm(last); m=.5*(c+last); q=(ag>.6*na)&(e>best)&(e>4*v)
            mm=nrm(m); r=[(A*m).sum(-1)/(NA*mm+1e-9),(B*m).sum(-1)/(NB*mm+1e-9),(A*m).sum(-1)/(mm**2+1e-9),(B*m).sum(-1)/(mm**2+1e-9)]
            for i in range(4): out[i]=np.where(q,r[i],out[i])
            pl=np.where(q,k,pl); best=np.where(q,e,best)
        last=c
    d=cv2.distanceTransform(1-near.astype('u1'),cv2.DIST_L2,5)[:H*16,:W*16].reshape(H,16,W,16).min((1,3)); inner=np.zeros((H,W),bool); inner[16:-16,16:-16]=True
    for what,m in (('light over white in the cell',d<1),('1 to 48 px from it',(d>=1)&(d<48)),('further',d>=48)):
        g=(best>0)&(m&inner)[...,None]; t=out[1]-out[0]; s=out[3]-out[2]
        print('%s %-30s %6d cells: likeness %.4f -> %.4f, strength %.3f -> %.3f; likeness fell by >.02: %d, rose: %d; by >.1: %d, %d; strength fell by >.1: %d, rose: %d'%(n,what,g.sum(),out[0][g].mean(),out[1][g].mean(),np.median(out[2][g]),np.median(out[3][g]),(t[g]<-.02).sum(),(t[g]>.02).sum(),(t[g]<-.1).sum(),(t[g]>.1).sum(),(s[g]<-.1).sum(),(s[g]>.1).sum()),flush=True)
    t=np.where((best>0)&((d>=1)&inner)[...,None],out[1]-out[0],0)
    for q in t.ravel().argsort()[:10]: i,j,c=np.unravel_index(q,t.shape); print('   fell most: %d,%d,%d  %s %.2f to %.2f'%(X+16*j+8,Y+16*i+8,w.numbers[pl[i,j,c]],'RGB'[c],out[0][i,j,c],out[1][i,j,c]))
