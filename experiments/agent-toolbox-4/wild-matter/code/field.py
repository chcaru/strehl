"""The field 'film': thickness from colour for both wings, half size, only where a mirror glint shows the film's colour. Saves nm on turn 1, purity, light, mask, too-pure."""
from lib import *; from invert import *
m=np.load(D+'master.npy',mmap_mode='r'); G=np.load(D+'G4.npy'); H,Wd=9504//2,6336//2
c=np.empty((H,Wd,3),np.float32)
for y in range(0,H,264):
    a=np.array(m[2*y:2*y+528],np.float32)*DN; g=cv2.resize(G,(Wd*2,9504),interpolation=cv2.INTER_LINEAR)[2*y:2*y+528] if False else cv2.resize(G[y//2:y//2+132],(Wd*2,528),interpolation=cv2.INTER_LINEAR)
    c[y:y+264]=cam(a-g).reshape(264,2,Wd,2,3).mean((1,3))
wing=cv2.resize(np.load(D+'wing4.npy'),(Wd,H),interpolation=0)>0
n=np.maximum(c.max(-1),0); g=lambda x,s: cv2.GaussianBlur(x,(0,0),s)
# a scratch, a vein or a speck is thin and white; a glint in a pane is broad: keep what survives an opening of 7 px (14 px of the master)
broad=cv2.morphologyEx(n,cv2.MORPH_OPEN,cv2.getStructuringElement(2,(7,7)))
s=np.minimum(1.,400/np.maximum(n,1))*np.where(n<2.2*broad+60,1,.05)                 # weight: every place counts by its chroma, sparks and threads hardly
C=np.stack([g(np.maximum(c[...,i],0)*s,3.) for i in range(3)],-1); f=Film(); d,b,r=f.orders(C,3); u,v=chroma(C)
back=cv2.resize(cv2.medianBlur(cv2.resize(broad,None,fx=.25,fy=.25,interpolation=3).clip(0,60000).astype(np.uint16),5),(Wd,H)).astype(np.float32); back=cv2.erode(cv2.resize(broad,None,fx=.125,fy=.125,interpolation=3),np.ones((9,9)));back=cv2.resize(back,(Wd,H))
M=wing&(broad>220)&(broad>3*back+40)&(r>.055)
# a flake is white and stands on the wing; the lamp's sheet is refused as a whole, by its line (see turns.py)
L=np.array([(236,300),(236,420),(256,510),(300,700),(370,800),(470,862),(580,912),(706,935),(706,0),(330,0)])*2; sheet=np.zeros((H,Wd),np.uint8); cv2.fillPoly(sheet,[L.astype(np.int32)],1); sheet=(sheet>0)&wing
M=cv2.morphologyEx(M.astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9),np.uint8)); k,l,st,_=cv2.connectedComponentsWithStats(M); M=np.isin(l,1+np.flatnonzero(st[1:,4]>250))
np.savez(O+'tmp/film.npz',nm=d[...,0].astype(np.float32),nm2=d[...,1].astype(np.float32),b=b.astype(np.float32),r=r.astype(np.float32),n=n,M=M,sheet=sheet,wing=wing); np.save(O+'tmp/cam2.npy',c)
q=M&~sheet; x=d[...,0][q]; print('film glints cover %.2f %% of the wings'%(100*q.sum()/wing.sum()),'patches',cv2.connectedComponents(q.astype(np.uint8))[0]-1,'turn-1 nm pct 5 25 50 75 95',np.percentile(x,[5,25,50,75,95]).round(0),'turn 2',np.percentile(d[...,1][q],[5,25,50,75,95]).round(0))
print('too pure by .15 for turn 1,2,3:',[(b[q][:,i]<-.15).mean().round(3) for i in range(3)])
k,l,st,ce=cv2.connectedComponentsWithStats(q.astype(np.uint8)); out=np.array([[(b[l==i][:,j]<-.15).mean()>.05 for j in range(3)] for i in range(1,k) if st[i,4]>1200]); print('patches over 1200 px:',len(out),'turn 1,2,3 ruled out in',out.sum(0))
import matplotlib; cm=(matplotlib.colormaps['turbo'](np.clip((d[...,0]-140)/120,0,1))[...,:3]); o=enc(np.minimum(n/900,1))[...,None]*.5; o=np.where(M[...,None],cm,o); cv2.imwrite(O+'tmp/field.png',(cv2.resize(o,None,fx=.33,fy=.33,interpolation=3)[...,::-1]*255).astype(np.uint8))
