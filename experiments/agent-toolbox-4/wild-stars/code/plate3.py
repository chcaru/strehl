"""python plate3.py : the whole scarab sharpened with the lens measured in one window of it"""
from tone import *; import tifffile; from PIL import Image, ImageDraw, ImageFont
Ft=lambda s:ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',s); white,grey,amber=(232,232,226),(150,150,146),(236,172,60)
A=tifffile.memmap('G:/strehl-work/qf-c27/masters/green-scarab/unset/master.tiff',mode='r'); B=np.load('../m/scarab-whole-own.npy',mmap_mode='r'); H,W=A.shape[:2]     # lying; upright (X,Y): Y = W-1-x, X = y
def cut(M,X,Y,n): return np.rot90(np.asarray(M[X:X+n,W-Y-n:W-Y]).astype(np.float32))
s=np.asarray(A[::4,::4]).astype(np.float32); s=cv2.GaussianBlur(np.rot90(s),(0,0),.7); lum=cv2.GaussianBlur(s.max(-1),(0,0),2); gr=np.percentile(lum,30); k=np.clip((lum-gr*1.5)/(gr*2),0,1)[...,None]; w=tone(np.maximum(s,0)*k,3.2)
im=Image.new('RGB',(2400,3200),(0,0,0)); d=ImageDraw.Draw(im); T=lambda x,y,s,z=28,c=grey,a='la':d.text((x,y),s,font=Ft(z),fill=c,anchor=a)
T(48,34,'One lens for the whole beetle',56,white); T(48,106,'The lens was measured from 60 glints inside the small square. The same lens, laid over the whole picture, also tightens points thousands of pixels away.',28)
h=1500; f=h/w.shape[0]; ww=int(w.shape[1]*f); x0,y0=48,160; im.paste(Image.fromarray(u8(cv2.resize(w.astype(np.float32),(ww,h),interpolation=cv2.INTER_AREA))),(x0,y0)); q=f/4
box=lambda X,Y,a,b,c,l=2:d.rectangle((x0+X*q,y0+Y*q,x0+(X+a)*q,y0+(Y+b)*q),outline=c,width=l)
box(3584,W-5588,1800,2004,amber,3)
PL=((2140,620,'front claw, left'),(2590,1520,'by the eye'),(3140,2490,'the small shield'),(1800,7500,'hind foot, left'),(5960,4470,'middle foot, right'),(4190,8080,'hind foot, right')); n=128; z=3
import numpy as np
f2=np.load('../m/scarab-field2.npz'); V,dist=f2['V'],f2['dist']; tx=x0+ww+60; ty=200; T(tx,ty,'4,220 lone points of light, all over the animal',34,white); ty+=64
T(tx,ty,'how far from the square',26); T(tx+560,ty,'light leans to one side by',26,grey); ty+=36; T(tx+560,ty,'today',26,white); T(tx+800,ty,'measured lens',26,amber); ty+=44
for nm,m in (('inside it',dist==0),('up to 1,500 px',(dist>0)&(dist<1500)),('farther than that',dist>=1500)):
    T(tx,ty,nm,32,white); T(tx+560,ty,'%.0f %%'%(100*np.median(V[m,1])),40,white); T(tx+800,ty,'%.0f %%'%abs(100*np.median(V[m,4])),40,amber); ty+=58
ty+=30; T(tx,ty,'light within 1.5 px of its middle',26); ty+=40; T(tx+560,ty,'%.0f %%'%(100*np.median(V[:,0])),40,white); T(tx+800,ty,'%.0f %%'%(100*np.median(V[:,3])),40,amber); ty+=90
for t in ('A perfect, round lens leans by 0 %.','This one leans the same way everywhere:','most likely one element, or the converter,','sits a little off its axis.','','Computed from the captured light. Nothing drawn.','Weak: grain rises where the skin is dark;','2 % of lit pixels in the square turn too dark;','far from the square 3 % of the lean stays.'): T(tx,ty,t,30); ty+=42
X,Y,nn,zz=1745,4300,140,4; a,b=cut(A,X,Y,nn),cut(B,X,Y,nn); g=.55/np.percentile(cv2.GaussianBlur(a.max(-1),(0,0),1),95); ty=1062
for j,v in enumerate((a,b)): im.paste(Image.fromarray(cv2.resize(u8(tone(np.maximum(v,0),g)),(nn*zz,nn*zz),interpolation=cv2.INTER_NEAREST)),(tx+j*(nn*zz+8),ty+38))
T(tx,ty,'7  rim of the left wing case',26,white); T(tx+nn*zz+8,ty,'measured lens',26,amber); box(X,Y,nn,nn,white,2); T(x0+X*q-24,y0+Y*q-14,'7',26,white)
y=y0+h+40
for i,(X,Y,nm) in enumerate(PL):
    cx=48+(i%3)*784; cy=y+(i//3)*(n*z+100); a,b=cut(A,X,Y,n),cut(B,X,Y,n); g=.55/np.percentile(cv2.GaussianBlur(a.max(-1),(0,0),1),97); gr_=max(np.percentile(a.max(-1),2),0)*.6
    for j,v in enumerate((a,b)): im.paste(Image.fromarray(cv2.resize(u8(tone(np.maximum(v-gr_,0),g)),(n*z,n*z),interpolation=cv2.INTER_NEAREST)),(cx+j*(n*z-10+4),cy+40)) if 0 else im.paste(Image.fromarray(cv2.resize(u8(tone(np.maximum(v-gr_,0),g))[:,:126],(126*z,n*z),interpolation=cv2.INTER_NEAREST)),(cx+j*382,cy+40))
    T(cx,cy,f'{i+1}  {nm}',26,white); T(cx+382,cy,'measured lens',26,amber); box(X,Y,n,n,white,2); T(x0+(X+n)*q+8,y0+Y*q-14,str(i+1),26,white)
y+=2*(n*z+100); T(48,y-10,'Left of each pair: the finished picture of today. Three times full size, both lit alike.',26); im=im.crop((0,0,2400,y+40)); im.save('../out/scarab-whole-own-lens-2400.jpg',quality=92); print(im.size)
