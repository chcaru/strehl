import numpy as np, cv2, tifffile, sys
from see import load
from grade import norm, haze, DN, g
from where import D, W
up=np.load(D+'clean.npy',mmap_mode='r')
def lab(f,x,y,s):
    a=np.asarray(load(f)[y-s:y+s,x-s:x+s]).astype(np.float32); a/=65535 if a.max()>255 else 255
    return cv2.cvtColor(a,cv2.COLOR_RGB2Lab)
def bands(z):
    o=[];p=z
    for s in (1,3,10,30): q=g(p if s==1 else z,s); o.append((p-q)[100:-100,100:-100].std()); p=q
    o.append(p[100:-100,100:-100].std()); return np.round(o,2)
print('bands: <1, 1-3, 3-10, 10-30, >30 px sigma')
S=300
for y in (4700,5400,6100,6700,7200):
  c=3250-45*(y-3400)/4600
  for off in (350,600):
    for n,x in (('left',int(c-off)),('right',int(c+off))):
      v=np.asarray(up[y-S:y+S,x-S:x+S]).astype(np.float32)*DN; l=np.log2(norm(haze(v,.3))+3)
      r=[('stops',bands(l),np.median(l).round(1))]
      for k,f in (('B',W+'look/deep.tiff'),('C',W+'look/matched.tiff'),('bar',W+'bar/seen.tiff')):
        z=lab(f,x,y,S)[...,0]; r.append((k,bands(z),np.median(z).round(1)))
      print(y,off,n,' | '.join('%s %s med %s'%(a,' '.join('%5.2f'%i for i in b),m) for a,b,m in r))
print('eyes, hue angle / chroma / L')
for x,y in ((2628,1352),(3636,1360),(2500,1450),(3700,1450)):
    v=np.asarray(up[y-60:y+60,x-60:x+60]).astype(np.float32)*DN; m=v.reshape(-1,3).mean(0); u=(m/m.max()*.6).astype(np.float32); q=np.where(u<=.0031308,u*12.92,1.055*np.maximum(u,1e-6)**(1/2.4)-.055).astype(np.float32)
    A=cv2.cvtColor(q[None,None],cv2.COLOR_RGB2Lab)[0,0]; print((x,y),'master',m.round(0),'hue %.0f C %.0f'%(np.degrees(np.arctan2(A[2],A[1])),np.hypot(A[1],A[2])),end=' ')
    for k,f in (('bar',W+'bar/seen.tiff'),('A',W+'look/tone_only.tiff'),('B',W+'look/deep.tiff'),('C',W+'look/matched.tiff')):
        z=lab(f,x,y,60).reshape(-1,3).mean(0); print(k,'L %.0f hue %.0f C %.0f'%(z[0],np.degrees(np.arctan2(z[2],z[1])),np.hypot(z[1],z[2])),end='; ')
    print()
