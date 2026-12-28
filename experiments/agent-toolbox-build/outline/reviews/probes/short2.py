from base import *
import json
n=sys.argv[1]; P=[tuple(map(int,p.split(','))) for p in sys.argv[3:]]; r=50; k=3
fin={'scarab':'green-scarab-a2','beetle':'black-jewel-beetle-b-deep'}[n]
m=up({'scarab':M0,'beetle':G+'qf-c27/masters/black-jewel-beetle/ring-floor-hits/master.tiff'}[n]); ch=cv2.imread(f'C:/strehl-scratch/impl/wt/tb-review-outline/finishes/{fin}/chosen/outline.png',-1)
new=np.load(f'body-{n}-master.npy',mmap_mode='r'); old=np.load(f'G:/strehl-work/tb-outline/measured/{n}-master.npy',mmap_mode='r'); T=[]
def cut(a,x,y):
    o=np.zeros((2*r,2*r,*a.shape[2:]),np.float32); y0,x0=max(y-r,0),max(x-r,0); c=np.asarray(a[y0:y+r,x0:x+r]); o[y0-y+r:y0-y+r+c.shape[0],x0-x+r:x0-x+r+c.shape[1]]=c; return o
for x,y in P:
    c=cut(m,x,y); a=big(soft(c,14848/8),k)[...,::-1].copy(); v=big(soft(c,14848/60),k)[...,::-1].copy(); u=v.copy()
    for q,col in ((cut(ch,x,y)>8,(255,160,60)),(cut(old,x,y)>0,(40,40,255)),(cut(new,x,y)>0,(0,255,255))):
        cs,_=cv2.findContours(big(q.astype(np.uint8),k),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE); cv2.drawContours(u,cs,-1,col,1)
    cv2.putText(v,f'{x},{y}',(4,14),0,.45,(255,255,255),1); T.append(np.pad(np.hstack([a,v,u]),((2,2),(2,2),(0,0)),constant_values=110))
if len(T)%2: T.append(np.zeros_like(T[0]))
cv2.imwrite(sys.argv[2],np.vstack([np.hstack(T[j:j+2]) for j in range(0,len(T),2)]))
