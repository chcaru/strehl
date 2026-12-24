"""A place in the master and the same place in single shots: is the colour the capture's or the merge's?"""
from raw import *
import sys
m=np.load(D+'master.npy',mmap_mode='r'); x,y,n=map(int,sys.argv[2:5]); x0,y0=(x-n//2)//2*2,(y-n//2)//2*2
G=np.load(D+'G4.npy')[y//4,x//4]
a=cam(np.array(m[y0:y0+n,x0:x0+n],np.float32)*DN-G).reshape(n//2,2,n//2,2,3).mean((1,3)); r=[a]
hp=lambda g:(g-cv2.GaussianBlur(g,(0,0),3)).astype(np.float32); f=lambda v:np.log2(np.maximum(v,1)+8).astype(np.float32)
for k in sys.argv[5:]:
    q=shot(k); bl=np.median(q[1000:3000:4,-200:-60:4],(0,1)); c=((q-bl)*WB).astype(np.float32); p=60; Y,X=max(y0//2-p,0),max(x0//2-p,0); w=c[Y:y0//2+n//2+p,X:x0//2+n//2+p]
    t=cv2.matchTemplate(hp(f(w[...,1])),hp(f(a[...,1])),cv2.TM_CCOEFF_NORMED); _,s,_,(i,j)=cv2.minMaxLoc(t); w=w[j:j+n//2,i:i+n//2]; print(k,'black',bl,'match %.2f'%s,i+X-x0//2,j+Y-y0//2); r.append(w)
s=np.percentile(a.max(-1),97)
def tone(t): k=t.max(-1,keepdims=True); return enc(np.maximum(t,0)/(k+1e-3)*(1-np.exp(-np.maximum(k,0)/s*1.5)))
cv2.imwrite(O+'tmp/'+sys.argv[1]+'.png',(np.hstack([cv2.resize(tone(t),None,fx=2 if n<600 else 1,fy=2 if n<600 else 1) for t in r])[...,::-1]*255).astype(np.uint8))
b=[cv2.blur(t.astype(np.float32),(9,9)) for t in r]; k=a.max(-1); i=np.argsort(cv2.blur(k.astype(np.float32),(9,9)).ravel())[-4000::400]
for j in i: print(*[ (t.reshape(-1,3)[j]).round(0) for t in b])
np.save(O+'tmp/'+sys.argv[1]+'.npy',np.stack(r))
