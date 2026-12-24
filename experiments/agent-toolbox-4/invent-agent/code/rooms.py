import sys; sys.path.insert(0,'code')
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
F='C:/Windows/Fonts/bahnschrift.ttf'
def font(sz):
    f=ImageFont.truetype(F,sz); f.set_variation_by_name('Light'); return f
a=np.load('cy.npy',mmap_mode='r'); H,W=a.shape[:2]
C=[('the eye',2430,420,600),('the feeler',3930,560,580),('the crater',2100,1420,580),
   ('the shin',1200,1560,560),('the reef',3700,2580,640),('the river',1840,3160,640),
   ('the foot',520,4020,680),('the shore',2260,3780,800),('the keystone',2900,2560,520),
   ('the ice',2380,5080,720),('the tip',2780,7180,740)]
c=560; g=14; cap=34; m=40; cw=3*c+2*g+2*m; foot=92; ch=m+4*(c+cap)+3*g+foot
I=Image.new('RGB',(cw,ch)); d=ImageDraw.Draw(I); f=font(24); dim=(150,148,142)
for i,(n,x,y,s) in enumerate(C):
    q=(a[y:y+s,x:x+s]>>8).astype('uint8'); Image.fromarray(q).save(f"rooms/{i+1:02d}-{n[4:]}.jpg",quality=96,subsampling=0)
    q=cv2.resize(q,(c,c),interpolation=cv2.INTER_AREA if s>=c else cv2.INTER_CUBIC); X=m+(i%3)*(c+g); Y=m+(i//3)*(c+cap+g)
    I.paste(Image.fromarray(q),(X,Y)); d.text((X,Y+c+6),f'{i+1}  {n}',font=f,fill=(196,194,186)); d.text((X+c,Y+c+6),f'{x}, {y}   {s} px',font=font(20),fill=dim,anchor='ra')
X=m+2*(c+g); Y=m+3*(c+cap+g); k=c/H; w=int(W*k); q=cv2.resize((np.asarray(a)>>8).astype('uint8'),(w,c),interpolation=cv2.INTER_AREA)
q=(q*.62).astype('uint8'); I.paste(Image.fromarray(q),(X+(c-w)//2,Y)); x0=X+(c-w)//2
for i,(n,x,y,s) in enumerate(C):
    r=(x0+x*k,Y+y*k,x0+(x+s)*k,Y+(y+s)*k); d.rectangle(r,outline=(235,233,225),width=1); d.text((r[2]+4,r[1]-3),str(i+1),font=font(18),fill=(235,233,225))
d.text((X,Y+c+6),'where they are',font=f,fill=(196,194,186))
yy=ch-foot+18; d.line((m,yy,cw-m,yy),fill=(90,90,86),width=1)
d.text((m,yy+12),'Eleven pictures inside one picture. An agent looked at all of it at full size, 30 frames, and kept these. Cut out, nothing else done.',font=font(22),fill=dim)
d.text((m,yy+40),'Under each: its corner and its side in the full picture. At full size each is a file of its own. The names are only names.',font=font(22),fill=dim)
k2=2400/max(I.size); I=I.resize((round(I.size[0]*k2),round(I.size[1]*k2)),Image.LANCZOS)
I.save('rooms/eleven-rooms-2400.jpg',quality=93,subsampling=0); print(I.size)
