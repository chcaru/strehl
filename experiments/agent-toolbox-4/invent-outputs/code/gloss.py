import numpy as np,cv2,tifffile
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(4)
m=tifffile.memmap('G:/strehl-work/qf-c27/masters/cyphogastra-crossed/ring-floor-hits/master.tiff',mode='r')
C=np.rot90(np.concatenate([np.asarray(m[r:r+192]).reshape(96,2,4752,2,3).mean((1,3)) for r in range(0,6336,192)])).astype('f4').copy(); H=np.load('cy-2.npy').astype('f4')
C=cv2.warpAffine(C,np.float32([[1,0,-2.9],[0,1,.4]]),(3168,4752),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
A=cv2.resize(np.array(np.load('G:/strehl-work/agent-develop-cyphogastra/m/floor/alpha.npy',mmap_mode='r')),(3168,4752),interpolation=cv2.INTER_AREA).astype('f4')/255
q=lambda a:cv2.resize(a,None,fx=1/16,fy=1/16,interpolation=cv2.INTER_AREA); h,c,a=q(H),q(C),q(A)>.99
r=h[a]/np.maximum(c[a],1e-5); print('harsh over crossed, colour by colour, percentiles 1 5 10 25 50 75 95:'); 
for k in range(3): print(np.round(np.percentile(r[:,k],[1,5,10,25,50,75,95]),2))
# the matt parts hold the least shine: the 5th percentile of the ratio is taken as the exposure ratio (a guess that is marked)
e=np.percentile(r.min(1),5); S=np.maximum(H-e*C,0)*A[...,None]; B=C*A[...,None]
print('exposure ratio taken',e,'| share of harsh light that is shine, median place %.2f'%np.median((q(S)[a].sum(1)/h[a].sum(1))))
E=lambda v:np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)
def t(v,p): g=.8/np.percentile(v.max(2)[A>.9],p); v=v*g; n=v.max(2,keepdims=True); return v*(1-np.exp(-n))/np.maximum(n,1e-6)
b=E(t(B,96)); s=E(t(S,97)).max(2)[...,None].repeat(3,2)
im=np.hstack([x[480:4420,190:3010] for x in (b,s)]); im=cv2.resize(im.astype('f4'),None,fx=2400/im.shape[1],fy=2400/im.shape[1],interpolation=cv2.INTER_AREA)
pad=np.zeros((130,2400,3),'f4'); p=Image.fromarray((np.clip(np.vstack([im,pad]),0,1)*255+.5).astype('u1')); d=ImageDraw.Draw(p); f=ImageFont.truetype('C:/strehl-scratch/impl/tb3-plate-and-motion/fonts/barlowcondensed-BarlowCondensed-Regular.ttf',42); y=im.shape[0]+20
d.text((60,y),'plate one, in ink: the body, its shine held back',font=f,fill=(185,)*3); d.text((1260,y),'plate two, in clear varnish: the shine alone',font=f,fill=(185,)*3)
d.text((60,y+50),'captured under crossed light',font=f,fill=(120,)*3); d.text((1260,y+50),'harsh light less crossed light: computed',font=f,fill=(120,)*3)
p.save('../two-plates.jpg',quality=92,subsampling=0); print(p.size)
