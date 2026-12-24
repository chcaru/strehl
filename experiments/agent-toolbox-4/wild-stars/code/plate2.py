"""python plate2.py : one window of the scarab, today's picture beside the one sharpened with the measured lens"""
from tone import *; from PIL import Image, ImageDraw, ImageFont
Ft=lambda s:ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',s); white,grey,amber=(232,232,226),(150,150,146),(236,172,60)
r=np.load('../m/scarab-rest.npz'); U={k:np.rot90(r[k]) for k in ('none','engine','round','measured')}
key=cv2.GaussianBlur(np.maximum(U['none'],0).mean(-1),(0,0),2.5); hi=np.percentile(key,12)*2.2; lo=np.percentile(key,12)*1.15; key=np.clip((key-lo)/(hi-lo),0,1); key=(key*key*(3-2*key))[...,None]      # the empty ground goes to black, the same key for all four
pic=lambda k,y,x,h,w:tone(np.maximum(U[k][y:y+h,x:x+w],0)*key[y:y+h,x:x+w],2.7)
im=Image.new('RGB',(2400,3100),(0,0,0)); d=ImageDraw.Draw(im); T=lambda x,y,s,z=28,c=grey,a='la':d.text((x,y),s,font=Ft(z),fill=c,anchor=a)
T(48,34,'The scarab, sharpened with its own lens',56,white); T(48,106,'Captured at f/5.6. Every pixel at full size. Nothing drawn: light the lens had spread is moved back to where the measured lens says it came from.',28)
y=160; W,H=1140,1000; Y0,X0=470,655
for q,(k,a) in enumerate((('engine','today: the restoration on by default'),('measured','with the lens measured from the beetle'))):
    im.paste(Image.fromarray(u8(pic(k,Y0,X0,H,W))),(48+q*(W+24),y+44)); T(48+q*(W+24),y,a,30,white if q==0 else amber)
y+=H+80; CR=((1035,985,'rim of the wing case'),(560,1418,'the knee: granules and hairs'),(385,1240,'fine furrows by the shoulder')); s=4; cw,ch=142,110
for k,(q,a) in {'none':(0,'plain merge'),'engine':(1,'today'),'round':(2,'as if the lens were round'),'measured':(3,'measured lens')}.items(): T(48+q*580,y,a,28,amber if q==3 else white)
y+=42
for (yy,xx,nm) in CR:
    for q,k in enumerate(('none','engine','round','measured')):
        im.paste(Image.fromarray(cv2.resize(u8(pic(k,yy,xx,ch,cw)),(cw*s,ch*s),interpolation=cv2.INTER_NEAREST)),(48+q*580,y))
    T(48,y+ch*s+6,nm+', four times full size',24); y+=ch*s+46
for t in ('Look for: the yellow haze on the outer side of the rim is the lens (coma), not the beetle. It goes only when the lens is known.',
    'Weak: large glints get a dark edge and small black pits inside; the lens was measured here, not for the whole picture, where it differs.'): T(48,y+4,t,27); y+=36
im=im.crop((0,0,2400,y+24)); im.save('../out/scarab-own-lens-2400.jpg',quality=92); print(im.size)
