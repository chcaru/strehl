"""The failure behind crops/wing-failed.jpg: flakes picked by height and size alone, veins as fences.   python wing-failed.py"""
import sys, time; import kit, traits, cv2; from tree import *
q=np.maximum(kit.small('dfly',2)-9.6e-4,0); k=kit.keep('dfly',2)
x0,y0,x1,y1=1500,500,3300,2000
q=q[y0:y1,x0:x1]; k=k[y0:y1,x0:x1]; y=kit.lum(q)
g=np.log2(y+4e-4).astype(np.float32)
g=np.minimum(g,cv2.GaussianBlur(g,(0,0),12)+1.5)      # a bright flake may not outvote a vein
s1,_=traits.line(g,45,4,20); s2,_=traits.line(g,81,4,28)
s=np.maximum(s1,s2+.25)
weak=s>.62; seed=s>1.1
n,lab,st,_=cv2.connectedComponentsWithStats(weak.astype(np.uint8),connectivity=8)
has=np.zeros(n,bool); has[np.unique(lab[seed])]=True; ext=np.maximum(st[:,2],st[:,3])
vein=(has&(ext>70))[lab]; vein[lab==0]=False
fence=cv2.dilate(vein.astype(np.uint8),np.ones((3,3),np.uint8))>0
yy=y.copy(); yy[fence]=0
T=Tree(yy,shots=8)
h=T.top.astype(np.int32)-T.base.astype(np.int32)
b=unlevel(T.base.astype(np.float32),8); r=unlevel(T.top.astype(np.float32),8)/np.maximum(b,3e-4)
S=T.stat(np.maximum(s,0))
hue=(q.max(-1)-q.min(-1))/np.maximum(q.max(-1),1e-6)
C=T.stat(hue*np.minimum(y,1))/np.maximum(T.stat(np.minimum(y,1)),1e-9)
ok=(T.area<16000)&(h>8)&(r>1.5)&(C<.55)
t,rows=T.pick(ok); print('things',len(rows),'share',(t>=0).mean())
g0=T.spread(t,(rows,np.zeros(len(rows),np.float32)))
o=T.regain(g0); o[fence]=y[fence]
e=q*(o/np.maximum(y,1e-9))[...,None]
kind=np.where(t[...,None]>=0,np.uint8([255,120,0]),kit.show(q,.05)); kind[fence]=[0,160,255]
kit.sheet([[('before',kit.show(q,.05,k)),('things (orange), fence (blue)',kind),('after: things taken to the light they sit on',kit.show(e,.05,k))]],'out/wing-failed.jpg',.6)
c=np.s_[900:1200,900:1300]
kit.sheet([[('before',kit.show(q,.05,k)[c]),('',kind[c]),('after',kit.show(e,.05,k)[c])]],'out/wing-failed-crops.jpg',2)
