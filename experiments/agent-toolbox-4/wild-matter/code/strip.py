from raw import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
q=shot('000477'); bl=np.median(q[100:1500,20:250],(0,1)); print('black',bl)
c=(q-bl)*WB.astype(np.float32); c=cv2.blur(c,(4,4)); np.save(O+'tmp/hl.npy',c)
fig,ax=plt.subplots(1,3,figsize=(27,10))
d=np.arange(60,1200,2.)
for a,(nm,(x0,y0,x1,y1)) in zip(ax,dict(all=(480,60,1420,1900),strip=(1320,1240,1430,1900),leftedge=(480,560,960,1760)).items()):
    p=c[y0:y1:2,x0:x1:2].reshape(-1,3); k=p.max(-1); s=(k>250)&(p.min(-1)>5); p=p[s]; h=a.hexbin(np.log2(p[:,0]/p[:,1]),np.log2(p[:,2]/p[:,1]),C=np.log2(k[s]),gridsize=150,extent=(-3.2,2.2,-1.8,2.2)); plt.colorbar(h,ax=a)
    for cam_,col in (('7RM4','r'),('7CM2','m')):
        S=ssf(cam_); t=table(d,S,2940); a.plot(np.log2(t[:,0]/t[:,1]),np.log2(t[:,2]/t[:,1]),col,lw=1)
    t=table(d,ssf('7RM4'),2940)
    for D_ in range(150,1000,50):
        i=np.argmin(abs(d-D_)); a.text(np.log2(t[i,0]/t[i,1]),np.log2(t[i,2]/t[i,1]),str(D_),fontsize=11,weight='bold')
    a.set_title(nm+' %d'%s.sum()); a.set_xlim(-3.2,2.2); a.set_ylim(-1.8,2.2)
plt.tight_layout(); plt.savefig(O+'tmp/strip.png',dpi=60)
# along the strip
for y in range(1240,2000,25):
    r=c[y:y+25,1330:1420].reshape(-1,3); r=r[np.argsort(r.max(-1))[-300:]]; m=np.median(r,0); print(y*4//2, m.round(0),(m/m.max()).round(2))
# flakes above and under the line: grey things, long shot
