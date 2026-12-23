"""late.py: how far the picture has moved to B (share of the change) against how strong the faded rule is there."""
import numpy as np
from seamr import *
for tag,base,q,W,H,rules in (('B-d2','B-d',(512,512,384,384),1408,1408,('dk7','out7')),('B-d','B-d',(512,512,384,384),1408,1408,('cf2','cf7')),('B-j0b','B-j0',(704,128,256,256),1280,1376,('far7',)),('B-j0','B-j0',(704,128,256,256),1280,1376,('dk7',))):
    A=load(base,'none',W,H)[g].mean(0)
    for r in rules:
        B=load(tag,r+'-all',W,H)[g].mean(0)
        for f in (64,128):
            p=S/'out'/f'{tag}-{r}-in{f}.f32'
            if not p.exists() or f>=q[2]//2+1: continue
            J=load(tag,f'{r}-in{f}',W,H)[g].mean(0); t=sq(q,f,W,H); d=np.log((B+8)/(A+8)); m=np.abs(d)>.1; s=np.log((J+8)/(A+8))/np.where(m,d,1)
            print(tag,r,f'fade {f}: share of the change reached, median, at rule strength', '  '.join('%.1f:%.2f'%(a+.05,np.median(s[m&(t>=a)&(t<a+.1)])) for a in np.arange(0,1,.1)))
A=np.random.default_rng(1).random((2,512,512)).astype(np.float32)*100; B=A*1.3+np.roll(A,3,1)*.2
print('band join sanity: mask 1 gives B within %.4f, mask 0 gives A within %.4f'%(np.abs(bands(A,B,np.ones((512,512),np.float32))-B).max(),np.abs(bands(A,B,np.zeros((512,512),np.float32))-A).max()))
