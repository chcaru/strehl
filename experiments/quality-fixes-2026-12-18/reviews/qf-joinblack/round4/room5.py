"""6. `room` against today on the three finished windows: how large its changes are, in values of 255 as developed and in DN, and fine structure (1 to 4 px, green) in dark, faint places. Must fail: the same counts for `rule`."""
from lib5 import *
for n in ('beetle','dragonfly','scarab'):
    t=np.asarray(seen(n,'today','as-developed')).astype('i2'); g=np.ascontiguousarray(arm(n,'today')[...,1])*14848; hp=lambda a:cv2.GaussianBlur(a,(0,0),1)-cv2.GaussianBlur(a,(0,0),4); H=hp(g); faint=(g>20)&(g<400)
    for a in ('room','rule'):
        d=np.abs(np.asarray(seen(n,a,'as-developed')).astype('i2')-t).max(2); q=np.ascontiguousarray(arm(n,a)[...,1])*14848; K=hp(q); print('%s %-5s px off today by 1 or more of 255: %.4f %%, over 5: %d, over 25: %d, most %d | green off by over 1 DN %.3f %%, most %.0f DN | fine structure of faint places over today\'s %.4f'%(n,a,100*(d>0).mean(),(d>5).sum(),(d>25).sum(),d.max(),100*(np.abs(q-g)>1).mean(),np.abs(q-g).max(),np.sqrt((K[faint]**2).mean()/(H[faint]**2).mean())),flush=True)
