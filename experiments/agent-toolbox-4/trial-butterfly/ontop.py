"""The deep version as ONE LAYER over Strehl's own picture: its colour stays, only a gain is laid on. python ontop.py out.tiff"""
import grade as g,numpy as np,tifffile,sys,cv2
p=dict(ev=-.55,shade=0.,velvet=1.1,calm=0.,punch=1.18,sat=1.,top=6.,form=1.,each=0.)
# the velvet term must see the same broad light as before, so the map is made at the old exposure and moved down
q=dict(p,ev=.55); G=(g.maps(q)-.85).astype(np.float32); print('gain in stops, 1/50/99 %',np.percentile(G,[1,50,99]).round(2),'cut %',round(g.maps.cut*100,2))
a=np.rot90(tifffile.memmap('dev-cypho.tiff',mode='r')); H,W=a.shape[:2]
dec=lambda x:np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
lut=dec(np.arange(65536)/65535).astype(np.float32); o=tifffile.memmap(sys.argv[1],shape=(H,W,3),dtype=np.uint16,photometric='rgb'); top=0
xs=((np.arange(W,dtype=np.float32)-1.5)/4)[None]
for y in range(0,H,512):
    e=min(y+512,H); c=lut[np.asarray(a[y:e])]; ys=((np.arange(y,e,dtype=np.float32)-1.5)/4)[:,None]
    up=lambda f:cv2.remap(f,xs.repeat(e-y,0),ys.repeat(W,1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    m=np.maximum(np.asarray(g.m[y:e])@g.W,1e-5); d=np.clip(np.log2(m)-up(g.B),-2,2)*g.smooth(m,.002,.01)
    k=np.exp2(np.minimum(up(G)+(p['punch']-1)*d,0.)); c=c*k[...,None]*g.smooth(up(g.env),.0014,.006)[...,None]
    M=c.max(2); top=max(top,(M>1).mean()); c/=np.maximum(M,1)[...,None]; o[y:e]=(g.enc(c)*65535+.5).astype(np.uint16)
o.flush(); print('most of a strip held at the top',top)
