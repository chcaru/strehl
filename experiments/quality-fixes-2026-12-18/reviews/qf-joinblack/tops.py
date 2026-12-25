"""Crops of the glints that the mend's fold dims most: sharp plane (as the mend joins it), today's fold, the mend's fold; shown dark so that the tops are seen, 80 px at 4 x."""
import cv2
from mine import *
from win import *
from blind import show
guard(); R='G:/strehl-work/qf-review-joinblack/'; A={k:fold(k) for k in ('today','mend')}; P=np.load(R+'glints-mend.npy'); rows=[]
for x,y in ((4263,5029),(4100,4904),(4595,4212),(3835,5157)):
    a,b=x-3584,2*w-1-(y-3916); q=int(P[np.hypot(P[:,0]-a,P[:,1]-b).argmin(),2]); _,p=next(planes('mend',only={q})); s=np.s_[a-32:a+32,b-32:b+32]
    rows.append(np.hstack([np.rot90(show(v[s],.09)).repeat(5,0).repeat(5,1) for v in (p,A['today'],A['mend'])]+[np.rot90(show(v[s],1.6)).repeat(5,0).repeat(5,1) for v in (p,A['today'],A['mend'])]))
    print((x,y),'plane',q,'sum of green in 12 px round it, sharp, today, mend:',[int(v[a-6:a+7,b-6:b+7,1].sum()) for v in (p,A['today'],A['mend'])])
cv2.imwrite(R+'eye/tops.png',np.vstack(rows)[...,::-1])
