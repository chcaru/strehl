import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(2)
F='C:/strehl-scratch/impl/tb3-plate-and-motion/fonts/barlowcondensed-BarlowCondensed-Regular.ttf'
enc=lambda v:np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)
E=np.load('eng-lin.npy').astype('f4'); D=np.load('eng-parts.npz.npy')[...,0]
A=cv2.resize(np.array(np.load('G:/strehl-work/agent-develop-cyphogastra/m/floor/alpha.npy',mmap_mode='r')),(3168,4752),interpolation=cv2.INTER_AREA).astype('f4')/255
V=np.load('c-2.npy')
for s in (16,32,64):
    q=lambda a:cv2.resize(a,(3168//s,4752//s),interpolation=cv2.INTER_AREA); e,v,m=q(E),q(V*A[...,None]),q(A)>.98
    print('seen at 1 / %d: light of the lines over light of the photograph, median %.2f; correlation %.3f'%(s,np.median(e[m].sum(1)/v[m].sum(1)),np.corrcoef(e[m].ravel(),v[m].ravel())[0,1]))
def cap(im,a,b,mx=60,fs=44):
    p=Image.fromarray(im); d=ImageDraw.Draw(p); f=ImageFont.truetype(F,fs); H=im.shape[0]
    d.text((mx,H-fs*2.9),a,font=f,fill=(185,)*3); d.text((mx,H-fs*1.75),b,font=f,fill=(120,)*3); return p
W,H=1920,2400
s=cv2.resize(E[480:4300],None,fx=.578,fy=.578,interpolation=cv2.INTER_AREA); im=np.zeros((H,W,3),'f4'); x=(W-s.shape[1])//2; im[30:30+s.shape[0],x:x+s.shape[1]]=s[:H-30]
p=cap((np.clip(enc(im),0,1)*255+.5).astype('u1'),'every line is one position of the focus: 129 of 181 planes, each drawn where it was the sharp one','computed lines, filled with the photograph. stand back and they are the photograph'); p.save('../stack-of-lines.jpg',quality=93,subsampling=0)
# the same, stood up
y0,y1,x0,x1=520,4320,280,3100; E,D,A=E[y0:y1,x0:x1],D[y0:y1,x0:x1],A[y0:y1,x0:x1]; K=np.round(D).astype(int)
def tilt(tl,az,lift,zoom,name,W,H,cy=0,cx=0):
    cv=np.zeros((H,W,3),'f4'); ca,sa,ct,st=np.cos(az),np.sin(az),np.cos(tl),np.sin(tl); S=2.
    M0=np.array([[ca,-sa],[sa*ct,ca*ct]])*zoom*S; h,w=int(E.shape[0]/S),int(E.shape[1]/S)
    for k in range(34,163):
        e=cv2.resize(np.where((K==k)[...,None],E,0),(w,h),interpolation=cv2.INTER_AREA); r=cv2.resize((np.clip(D-k+.5,0,1)*(A>.4)).astype('f4'),(w,h),interpolation=cv2.INTER_AREA)
        o=M0@np.array([-w/2,-h/2]); M=np.c_[M0,[W/2+cx+o[0],H/2+cy+o[1]-(k-105)*lift*st]].astype('f4')
        e=cv2.warpAffine(e,M,(W,H),flags=cv2.INTER_LINEAR); r=cv2.warpAffine(r,M,(W,H),flags=cv2.INTER_LINEAR); cv=cv*(1-r[...,None])+e
    return (np.clip(enc(np.clip(cv,0,1)),0,1)*255+.5).astype('u1')
im=tilt(np.radians(50),np.radians(50),8.6,.58,'',2400,1800,cy=-60,cx=20)
p=cap(im,'every line is one position of the focus, and stands at its height','lines and view are computed, their light is the finished photograph. the height is set by eye: none was measured'); p.save('../stack-of-lines-standing.jpg',quality=93,subsampling=0)
