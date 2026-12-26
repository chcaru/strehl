import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard; memguard.limit(2.5)
import numpy as np, cv2
from scipy import ndimage as nd
R='G:/strehl-work/qf-review-joinblack/r5/fin/'; A='G:/strehl-work/qf-joinblack/round4/fin/'; F='G:/strehl-work/qf-joinblack/fresh/'
L=lambda p:np.load(p,mmap_mode='r')
for s in ('dragonfly','scarab','beetle'):
    for t in ('','-no-layer'):
        a,b=L(A+s+'/untied'+t+'.npy'),L(R+s+'/roomy'+t+'.npy')
        if a.shape!=b.shape: b=np.rot90(b)
        o=[p for p in (A+s+'/rule'+t+'.npy',A+s+'/on'+t+'.npy') if __import__('os').path.exists(p)]
        print(s,t,a.shape,b.shape,'untied v roomy differ',int((np.asarray(a)!=np.asarray(b)).sum()) if a.shape==b.shape else 'shape',
          '| v on',[int((np.asarray(a)!=np.asarray(L(p))).sum()) for p in o],flush=True)
IN=110
for t in ('','-no-layer'):
    d8=np.abs(L(F+'seen-untied%s-plain.npy'%t).astype('i2')-L(F+'seen-on%s-plain.npy'%t))
    d8b=np.abs(L(F+'seen-untied%s-bright.npy'%t).astype('i2')-L(F+'seen-on%s-bright.npy'%t))
    u,o=L(F+'untied%s.npy'%t),L(F+'on%s.npy'%t)
    print('fresh',t,'untied v on: values',float((u!=o).mean()),'shown most',d8.max(),'two stops up',d8b.max())
    for tone in ('plain','bright'):
      soft=lambda n:cv2.GaussianBlur(np.asarray(L(F+n),'f4'),(0,0),2)
      T,U,N=soft('seen-today-%s.npy'%tone),soft('seen-untied%s-%s.npy'%(t,tone)),soft('seen-today%s-%s.npy'%(t,tone))
      for nm,V in (('today',T),('today, same layer',N)):
        d=(U-V); e=np.abs(d).max(2); e[:60]=e[-60:]=0; e[:,:60]=e[:,-60:]=0
        for th in (15,25):
          lab,k=nd.label(e>th); n=np.bincount(lab.ravel(),minlength=k+1)
          ids=[i for i in range(1,k+1) if n[i]>=25]
          w=[(int(n[i]),[int(v) for v in np.median(np.argwhere(lab==i),0)[::-1]],round(float(np.median(d.mean(2)[lab==i])),1),round(float(np.median(V.mean(2)[lab==i])),0)) for i in ids[:12]]
          print('  ',tone,'untied v',nm,'over',th,':',len(ids),'patches of 25 px or more',w,flush=True)
