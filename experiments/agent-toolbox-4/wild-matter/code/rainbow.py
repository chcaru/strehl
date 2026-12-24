"""The gold edge of the sheet in one short RAW shot (no merge, nothing clipped): is it purer than any film, for any of the three cameras' curves, lamp heats and tilts?"""
from lib import *; from invert import *
c=np.load(O+'tmp/hl.npy'); L=np.array([(236,420),(256,510),(300,700),(370,800),(470,850),(580,904),(690,920)])*2
z=np.ones(c.shape[:2],np.uint8); cv2.polylines(z,[L.astype(np.int32)],False,0); dist=cv2.distanceTransform(z,2,5); n=c.max(-1); s=(dist<130)&(n>300); s[:, :440]=0
p=c[s]; hue=p[:,0]>p[:,2]*1.2                       # the gold and red side
for cam_ in ('7RM4','7CM2','7M4'):
    for T in (2700,2940,3200):
        d,b,r=Film(cam_,T).orders(p,3); print(cam_,T,'gold pixels',hue.sum(),'too pure (>.15) for every turn: gold %.2f'%(np.nanmax(b[hue],1)<-.15).mean(),'cyan %.2f'%(np.nanmax(b[~hue],1)<-.15).mean())
q=p[hue]; q=q/q.max(-1,keepdims=True); print('gold side R:G:B at 10,50,90 % of green',np.percentile(q,[10,50,90],0).round(2).tolist())
d,b,r=Film().orders(p,3); print('too pure for turn 1, 2: cyan side',[(b[~hue][:,i]<-.15).mean().round(2) for i in (0,1)],'gold side',[(b[hue][:,i]<-.15).mean().round(2) for i in (0,1)],'nm on turn 1, 2: cyan',np.median(d[~hue],0).round(0)[:2],'gold',np.median(d[hue],0).round(0)[:2])
