"""Does the shell's colour follow the slope of the depth map within one capture? It does not (one lamp, one angle at every glint).   python slope.py"""
import kit,cv2,numpy as np,tifffile; from colour import *
d=tifffile.TiffFile(kit.DEPTH['gs']/'result.depth.tif'); z=d.pages[0].asarray().astype(np.float32); con=d.pages[1].asarray(); print(z.shape,np.percentile(con,[5,25,50,75,95]))
g=kit.small('gs',2); g=np.maximum(g-4.6e-4,0); k=kit.keep('gs',2)
# light-weighted colour per 8 plane px cell (= 8 half px)
H,W=z.shape; c=g[:H*8,:W*8].reshape(H,8,W,8,3).mean((1,3)); on=k[:H*8,:W*8].reshape(H,8,W,8).mean((1,3))>.9
def sl(z,s):
    w=((con>np.percentile(con,40))&on).astype(np.float32); B=lambda a:cv2.GaussianBlur(a,(0,0),s)
    m=B(w); f=B(z*w)/np.maximum(m,1e-3); gy,gx=np.gradient(f); return np.hypot(gx,gy),m>.5
w,p=dominant(c); y=kit.lum(c)
for s in (2,4):
    G,ok=sl(z,s); ok&=on&(p>.5)&np.isfinite(w)&(y>np.percentile(y[on],50))
    print('sigma',s,ok.sum())
    e=np.quantile(G[ok],np.linspace(0,1,13))
    for a,b in zip(e[:-1],e[1:]):
        q=ok&(G>=a)&(G<b); print('  slope planes/cell %.2f..%.2f'%(a,b),q.sum(),'nm',np.round(np.percentile(w[q],[10,25,50,75,90])))
    print('  spearman',__import__('scipy.stats',fromlist=['x']).spearmanr(G[ok],w[ok]))
v=np.dstack([np.clip((w-450)/170,0,1)]*3); 
im=(np.where(on[...,None],cv2.applyColorMap((np.nan_to_num(v[...,0])*255).astype(np.uint8),cv2.COLORMAP_TURBO)[...,::-1],0))
im2=cv2.applyColorMap((np.clip(sl(z,3)[0]/4,0,1)*255).astype(np.uint8),cv2.COLORMAP_TURBO)[...,::-1]*on[...,None]
kit.save(cv2.resize(np.hstack([im,im2]).astype(np.uint8),None,fx=1.6,fy=1.6,interpolation=0),'out/slope.jpg')
