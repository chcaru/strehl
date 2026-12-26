"""Where the limit of 3 adds or takes light on dark ground of the whole scarab. Dark: the cure's green blurred by 12 px under 16 DN; ground: under 2 DN. A px gains over 2 DN."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(3)
import os
import numpy as np, tifffile, cv2
P=os.environ['PITCARD']+'/whole/scarab-'
u,a,b=[np.asarray(np.rot90(tifffile.memmap(P+x+'/master.tiff',mode='r'))[...,1],'f4')*14848 for x in ('unset','cure','cure3')]
s=cv2.GaussianBlur(a,(0,0),12); d=b-a
for n,m in (('dark under 16 DN',s<16),('ground under 2 DN',s<2),('all',s>-1e9)):
    print(n,'%d px; over 2 DN more: %d, less: %d; most %.1f, least %.1f'%(m.sum(),((d>2)&m).sum(),((d<-2)&m).sum(),d[m].max(),d[m].min()))
q=(np.abs(d)>2)&(s<16); n,l,st,ce=cv2.connectedComponentsWithStats(cv2.dilate(q.astype('u1'),np.ones((13,13),'u1'))); z=np.bincount(l[q],minlength=n); o=np.argsort(-z)[:16]
print([(int(ce[i][0]),int(ce[i][1]),int(z[i])) for i in o if z[i]])
w=(np.abs(d)>2); n,l,st,ce=cv2.connectedComponentsWithStats(cv2.dilate(w.astype('u1'),np.ones((13,13),'u1'))); z=np.bincount(l[w],minlength=n)
print('places in all: %d of 8 px or more'%(z[1:]>=8).sum()); y=ce[:,1]; print('below y 6700 or above 1500 (legs):',[(int(ce[i][0]),int(ce[i][1]),int(z[i])) for i in np.argsort(-z) if z[i]>=8 and i and (y[i]>6700 or y[i]<1500)][:24])
