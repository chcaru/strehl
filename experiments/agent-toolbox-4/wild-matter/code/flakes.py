"""Does the lamp's light end at the line, or does the wing change there? Things that only scatter (flakes, veins) against dark clear skin, by distance from the line."""
from lib import *
q=np.load(D+'q4.npy')*DN; G=np.load(D+'G4.npy'); m=np.load(D+'wing4.npy')>0; c=cam((q-G).astype(np.float32)); g=c[...,1]
L=np.array([(236,420),(256,510),(300,700),(370,800),(470,850),(580,904),(690,920)],np.float32)
z=np.zeros(g.shape,np.uint8); poly=np.r_[L,[(690,0),(236,0)]].astype(np.int32); cv2.fillPoly(z,[poly],1)
e=np.zeros(g.shape,np.uint8); cv2.polylines(e,[L.astype(np.int32)],False,1); dist=cv2.distanceTransform(1-e,2,5); dist=np.where(z>0,-dist,dist)
sat=1-c.min(-1)/np.maximum(c.max(-1),1); med=cv2.medianBlur(g.astype(np.float32),5); loc=cv2.blur(g.astype(np.float32),(3,3))
ok=m.copy(); ok[:, :300]=0; ok[:,680:]=0; ok[:600]=0; ok[1150:]=0
hi=cv2.morphologyEx(g.astype(np.float32),cv2.MORPH_OPEN,np.ones((5,5)))     # nothing thinner than 5 cells: flakes, not dust or veins
for a,b in [(-260,-160),(-160,-100),(-100,-60),(-60,-30),(-30,-10),(-10,10),(10,30),(30,60),(60,100),(100,160),(160,240)]:
    s=ok&(dist>a)&(dist<=b); f=s&(sat<.35)&(hi>np.percentile(hi[s&(sat<.35)],85)); k=s&(g<np.percentile(g[s],30))
    print(a,b,'flakes n',f.sum(),'light',np.percentile(g[f],[25,50,75]).round(0),'colour',np.median(c[f]/c[f].max(-1,keepdims=True),0).round(2),'| dark skin',np.median(c[k],0).round(1))
