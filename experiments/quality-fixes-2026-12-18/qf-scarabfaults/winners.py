import numpy as np, cv2, sys
sys.path.insert(0,'experiments/quality-fixes-2026-12-18/qf-scarabfaults')
import crop
O=crop.O; rows=[]
for x,y in [(4276,4444),(3960,4561),(4137,4517),(4371,4937),(4484,5320),(4400,4590)]:
    s=64; i,j=y-3916-s//2,x-3584-s//2; g=crop.gain(x,y); ims=[crop.side('a',x,y,s,g)]
    for l in range(7):
        w=np.load(O+'win-%d.npy'%l,mmap_mode='r')[i:i+s,j:j+s].astype(float)
        c=cv2.applyColorMap(np.clip((w-60)/110*255,0,255).astype(np.uint8),cv2.COLORMAP_TURBO)[...,::-1]/255.; ims.append(c)
    rows.append(np.hstack([np.pad(crop.grow(a,3),((0,4),(0,4),(0,0))) for a in ims]))
cv2.imwrite('G:/strehl-work/qf-scarabfaults/look/win.png',(np.vstack(rows)*255).astype(np.uint8)[...,::-1])
