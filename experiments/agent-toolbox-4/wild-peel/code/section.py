"""A section through the wings, read from focus alone: across, the wing; upwards, the captured planes."""
import sys;sys.path.insert(0,'code')
from show import *; from PIL import Image,ImageDraw,ImageFont
A=np.load('store/dfly-L0.npy',mmap_mode='r'); d=np.load('out/depths.npz'); rows=[1540,2020,2660]; K=range(44,124); ZS=7; W=2478; Wo=2400
f1=ImageFont.truetype('C:/Windows/Fonts/segoeuil.ttf',44); f2=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',24)
whole=np.load('store/dfly-whole.npy',mmap_mode='r'); PH=170; SH=len(K)*ZS; blk=SH+PH+70; C=np.zeros((130+blk*len(rows)+20,Wo,3),np.uint8); im=Image.fromarray(C); dr=ImageDraw.Draw(im)
dr.text((40,22),'A section through two wings, from focus alone',font=f1,fill=(232,232,228)); dr.text((40,82),'Across: the picture at the amber line. Upwards: captured planes. Light: how sharp each plane is there. Lower lines: the two wings as traced, drawn a little above.',font=f2,fill=(150,152,150))
for n,y in enumerate(rows):
    S=[]
    for k in K:
        a=np.asarray(A[k,y-60:y+60],np.float32).mean(-1); a=np.log2(np.maximum(a,1)+20); b=g(a,1.)-g(a,2.4); e=g(b*b,9)[60]; S.append(e)
    S=np.array(S)[::-1]; S=S-np.quantile(S,.06,axis=0); S=np.maximum(S,0); S=S/(np.quantile(S,.995,axis=0)+np.median(S.max(0))*.25); S=np.clip(S,0,1)**.55
    s=cv2.resize(S.astype(np.float32),(Wo,SH),interpolation=cv2.INTER_CUBIC); s=np.clip(s,0,1)[...,None]*np.array([205,222,235]); top=130+n*blk
    im.paste(Image.fromarray(s.astype(np.uint8)),(0,top+PH)); strip=np.asarray(whole[y-88:y+88],np.float32); p=look(rgb(strip)-ground(y-88,0,176,W)); im.paste(Image.fromarray(cv2.resize(p,(Wo,PH),interpolation=cv2.INTER_AREA)),(0,top))
    dr.line([(0,top+PH//2),(Wo,top+PH//2)],fill=(214,164,60),width=1)
    for q in range(50,121,10): yy=top+PH+(K[-1]-q)*ZS; dr.line([(0,yy),(14,yy)],fill=(150,152,150),width=1); dr.text((20,yy-16),str(q+1),font=f2,fill=(120,122,120))
    fz=lambda z:np.interp(np.arange(0,W,8),np.arange(77)*32+16,z[y//32])
    for z,lo,hi in ((d['zl'],0,1836),(d['zu'],[1200,1290,1500][n],W)):
        q=fz(z); pts=[(x*Wo/W,top+PH+(K[-1]-v)*ZS) for x,v in zip(range(0,W,8),q) if lo<=x<=hi]; dr.line([(a,b-26) for a,b in pts],fill=(214,164,60),width=1); 
im.save('out/section.jpg',quality=92); print(im.size)
