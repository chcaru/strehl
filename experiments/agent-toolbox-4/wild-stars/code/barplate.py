"""python barplate.py : the photograph, the standard error of every pixel of it, and what may be called uncertain"""
from tone import *; import json; from PIL import Image, ImageDraw, ImageFont
Ft=lambda s:ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',s); white,grey,amber=(232,232,226),(150,150,146),(236,172,60)
z=np.load('../m/bars.npz'); NDRAW=int(z['n']); B=z['B']; V=z['V']; rows=json.load(open('../m/bars.json')); cal=z['cal']
NOTES=('Smooth skin: the claim is right. Busy detail: the halves differ up to 1.6 times more, since they hold different planes of focus;','noise is not the only thing that parts them there. The noise model itself is good to about 20 %.','Made by adding fresh noise of the sensor to all 131 planes and running the real merge again, %d times.'%NDRAW)
rgb=np.stack([B[4],B[:4].mean(0),B[5]],-1).astype(np.float32); se=np.sqrt(V[:4].mean(0)); lv=np.maximum(B[:4].mean(0),1); rel=100*se/lv
print('rel error pct 10 50 90 99',np.percentile(rel,[10,50,90,99]).round(2),'share over 3 pct',(rel>3).mean().round(3),'over 10',(rel>10).mean().round(3))
up=lambda a:np.rot90(a); H,W=up(se).shape; k=1140/W; h=int(H*k); rs=lambda a:cv2.resize(up(a).copy().astype(np.float32),(1140,h),interpolation=cv2.INTER_CUBIC)
ph=rgb/np.percentile(rgb,99.5); ph=u8(np.clip(rs(ph),0,1)**.45)
def hue(t): t=np.clip(t,0,1)[...,None]; return u8(np.clip(t*2,0,1)*np.array([.93,.60,.16])*(1-np.clip(t*2-1,0,1))+np.clip(t*2-1,0,1)*np.array([1,.95,.85]))
top=float(np.percentile(rel,97)); top=max(3,round(top)); im=Image.new('RGB',(2400,h+760),(0,0,0)); d=ImageDraw.Draw(im); T=lambda x,y,s,q=28,c=grey,a='la':d.text((x,y),s,font=Ft(q),fill=c,anchor=a)
T(48,34,'A photograph with its error bars',56,white); T(48,106,'A black jewel beetle. How far each pixel would move through the noise of the sensor alone, were it all taken and merged again.',28); y=170
T(48,y,'the merge',28,white); T(1212,y,'its standard error, per cent of the pixel (computed)',28,amber); y+=42; im.paste(Image.fromarray(ph),(48,y)); im.paste(Image.fromarray(hue(rs(rel)/top)),(1212,y)); y+=h+24
bar=hue(np.tile(np.linspace(0,1,700)[None],(22,1))); im.paste(Image.fromarray(bar),(1212,y)); T(1212,y+30,'0',26); T(1912,y+30,f'{top} % or more',26,grey,'ra')
T(48,y,f'middle pixel {np.median(rel):.1f} %; one pixel in ten is over {np.percentile(rel,90):.1f} %',28,white); y+=90
T(48,y,'The test: merge the odd planes and the even planes apart. Do the two differ by as much as claimed?',34,white); y+=60
T(48,y,'green sites, from smooth skin to the busiest detail',26); x=760
for i,r in enumerate(rows[0][1]): T(x+i*250,y,('smoothest' if i==0 else 'busiest' if i==5 else ''),26)
y+=38; T(48,y,'difference found, over the difference claimed',28,white); [T(x+i*250,y-4,'%.2f'%r[2],36,amber) for i,r in enumerate(rows[0][1])]; y+=54
T(48,y,'share inside one claimed error (0.68 if fair)',28,white); [T(x+i*250,y-4,'%.2f'%r[3],36,white) for i,r in enumerate(rows[0][1])]; y+=66
for t in NOTES: T(48,y,t,28); y+=40
im=im.crop((0,0,2400,y+30)); im.save('../out/beetle-error-bars-2400.jpg',quality=92); print(im.size)
