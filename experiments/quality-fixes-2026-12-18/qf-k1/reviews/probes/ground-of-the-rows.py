"""Do the four rows of k1 lie at a depth step or in a ringed cell, where 3b lets no piece stand in a bar? The rules are those of places.py. It does not ask 3b's measure."""
import sys; sys.dont_write_bytecode=True
sys.path.insert(0,r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, cv2
AT,SIDE=(3328,2816),2080
first=np.load('G:/strehl-work/qf-mends2/edges-whole-2/rim-depth.npy')
box=np.ones((65,65),np.uint8); step=cv2.dilate(first,box).astype(int)-cv2.erode(first,box).astype(int)
high=np.load('G:/strehl-work/qf-strayplanes/d1/tops.npz')['high']
k=np.arange(len(high))[:,None,None]; sharp=first[8::16,8::16].astype(int)
own=np.take_along_axis(high,sharp[None],0)[0]; other=np.where(np.abs(k-sharp)>=5,high,-1).max(0)
ring=((other>.3*14848)&(other>=2*own)).repeat(16,0).repeat(16,1)
one=np.load('G:/strehl-work/qf-mends2/edges-whole-2/rim-shot-one.npy',mmap_mode='r'); lit=np.asarray(one).astype(np.float32).max(-1)/257>16
print('the part: lit',round(float(lit.mean()),3),'step on lit',round(float((step>4)[lit].mean()),3),'ringed on lit',round(float(ring[lit].mean()),3),'either',round(float((ring|(step>4))[lit].mean()),3))
i,j=np.mgrid[:SIDE,:SIDE]
for n,x,y in(('row 1',5274,3954),('row 3',4539,3147),('row 5',3644,3802),('row 6',3618,3520)):
    for r in(12,30):
        at=np.hypot(i-(y-AT[1]),j-(x-AT[0]))<=r
        print(n,'within',r,'px: step',round(float((step>4)[at].mean()),2),'ringed',round(float(ring[at].mean()),2),'sharp planes',int(first[at].min()),'to',int(first[at].max()),'planes moved within 32 px, middle',int(np.median(step[at])))
