import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard; memguard.limit(2.5)
import numpy as np, cv2
F='G:/strehl-work/qf-joinblack/fresh/'; L=lambda n,t='plain':np.load(F+'seen-%s-%s.npy'%(n,t),mmap_mode='r')
x0,y0=(int(v) for v in np.load(F+'about.npz')['at'])
arms=('today','today-no-layer','on-no-layer','untied-no-layer','untied'); H=36
for X,Y in ((3692,5119),(3577,5576),(2899,4514)):
    x,y=X-x0,Y-y0
    for t in ('plain','bright'):
      for h in (36,8):
        s=np.s_[y-h:y+h,x-h:x+h]; r=np.asarray(L('sharp',t)[s],'f4')
        print(X,Y,t,'square',2*h,{a:round(float(np.abs(np.asarray(L(a,t)[s],'f4')-r).mean()),1) for a in arms})
rows=[]
for x,y in ((1297,311),(1531,355),(1508,566),(91,1224),(458,1427),(569,1535)):
    y=min(y,1600-H); rows.append(np.hstack([np.pad(np.asarray(L(a)[y-H:y+H,max(x,H)-H:max(x,H)+H]).repeat(3,0).repeat(3,1),((0,4),(0,4),(0,0))) for a in ('today','today-no-layer','on-no-layer','untied-no-layer')]))
cv2.imwrite('G:/strehl-work/qf-review-joinblack/r5b/six.png',np.hstack([np.vstack(rows[:3]),np.vstack(rows[3:])])[...,::-1])
