# the light cut open: is the light conserved over the planes, and do the beams cross where the skin is sharp?
import numpy as np,cv2
cv2.setNumThreads(2)
P=np.load('scarab-planes.npy',mmap_mode='r'); print(P.shape,P.dtype)
G=np.stack([np.asarray(P[k,:,:,1]).astype('f4').clip(0,65000) for k in range(len(P))])
m=np.array([g.mean(dtype='f8') for g in G]); s=m[66:]
print('mean light, green, planes 66 to the last, all of them: largest over smallest %.4f'%(s.max()/s.min()), '| all planes %.4f'%(m.max()/m.min()))
# control: one plane 5 % too bright must show
c=s.copy(); c[50]*=1.05; print('the same with one plane 5 %% too bright: %.4f'%(c.max()/c.min()))
top=G.max(0); b=cv2.GaussianBlur(top,(0,0),1.5); big=cv2.dilate(b,np.ones((25,25)))
ys,xs=np.nonzero((b==big)&(b>np.percentile(b,99)))
tex=np.stack([cv2.Laplacian(cv2.GaussianBlur(g,(0,0),1),cv2.CV_32F) for g in G]); d=[];e=[]
rng=np.random.default_rng(1)
for y,x in zip(ys,xs):
    if not(40<x<G.shape[2]-40 and 40<y<G.shape[1]-40): continue
    w=G[:,y-1:y+2,x-1:x+2].mean((1,2)); k=int(w.argmax())
    if not 5<k<len(G)-5: continue
    r=tex[:,y-20:y+21,x-20:x+21]**2; r=r.copy(); r[:,14:27,14:27]=0      # the glint itself is left out
    d.append(k-int(r.sum((1,2)).argmax()))
    Y,X=rng.integers(40,G.shape[1]-40),rng.integers(40,G.shape[2]-40); r=tex[:,Y-20:Y+21,X-20:X+21]**2; e.append(k-int(r.sum((1,2)).argmax()))
print(len(d),'glints; crossing less sharpest texture round it, percentiles 10 25 50 75 90',np.percentile(d,[10,25,50,75,90]))
print('control, texture of a place taken by chance:',np.percentile(e,[10,25,50,75,90]))
