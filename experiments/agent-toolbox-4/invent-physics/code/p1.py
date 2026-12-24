"""where the harsh and the crossed capture put focus at different planes: is it where the shell is a curved mirror?"""
from lib import *
from scipy.ndimage import maximum_filter, median_filter
a=np.load(M+'Hd.npy'); b=np.load(M+'Xd.npy'); d=a[0]-b[0]; T=np.zeros((594,396),np.uint8); T2=np.load(M+'T2.npy'); T=cv2.resize(T2,(396,594),interpolation=cv2.INTER_AREA)>0; T=cv2.erode(T.astype(np.uint8),np.ones((9,9),np.uint8))>0
ok=T&(a[1]>1)&(b[1]>1); d=np.where(ok,d,0); print('trunk cells',ok.sum(),'median',np.median(d[ok]).round(2),'pct 1 5 95 99',np.percentile(d[ok],[1,5,95,99]).round(1),'over 4 planes',(np.abs(d[ok])>4).mean().round(3))
H=np.load(M+'fH.npy',mmap_mode='r'); B=np.load(M+'fB.npy',mmap_mode='r'); rows=[]
for s in (-1,1):
    e=np.where(s*d>0,np.abs(d),0); pk=(e==maximum_filter(e,15))&(e>3); y,x=np.nonzero(pk); o=np.argsort(-e[y,x])[:12]; r=[]
    print(s,[(int(x[i]*16+8),int(y[i]*16+8),round(float(d[y[i],x[i]]),1)) for i in o])
    for i in o:
        X,Y=x[i]*16+8,y[i]*16+8; c=np.s_[Y-100:Y+100,X-100:X+100]; r.append(np.concatenate([tone(np.asarray(H[c])),tone(np.asarray(B[c]),25)],0))
    rows.append(np.concatenate(r,1))
save(W+'see/p1.jpg',np.concatenate(rows,0))
