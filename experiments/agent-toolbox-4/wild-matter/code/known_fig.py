from known import *; from lib import enc; from PIL import Image,ImageDraw,ImageFont
from skimage.measure import find_contours
FN=lambda s,i=False: ImageFont.truetype('C:/Windows/Fonts/'+('constani' if i else 'constan')+'.ttf',s); INK,DIM,AMB=(226,222,212),(150,147,140),(222,170,92)
f=Film(); pg=Image.new('RGB',(2400,1500)); d=ImageDraw.Draw(pg); d.text((60,84),'A film of known thickness, read back',font=FN(58),fill=INK,anchor='ls')
y=150
for lo,hi in ((155,250),(320,430)):
    t=scape(lo,hi); c,m=photo(t,share=.25); D,B,r=read(c,f); k=0 if lo<200 else 1; e=(D[...,k]-t)
    n=c.max(-1,keepdims=True); a=enc(np.maximum(c,0)/(n+1e-3)*(1-np.exp(-np.maximum(n,0)/2500*1.4)))
    im=Image.fromarray((a*255).astype(np.uint8)).resize((1100,550)); b=Image.fromarray((a*.35*255).astype(np.uint8)).resize((1100,550),Image.LANCZOS); q=ImageDraw.Draw(b); s=1100/960
    zz=np.where(m,D[...,k],np.nan)
    for lv in range(int(lo//10*10),hi,10):
        for w in find_contours(np.where(m,t,np.nan),lv): q.line([(x*s,yy*s) for yy,x in w],fill=(120,150,165),width=5)
        for w in find_contours(zz,lv): q.line([(x*s,yy*s) for yy,x in w],fill=AMB,width=2)
    pg.paste(im,(60,y)); pg.paste(b,(1240,y)); d.text((60,y+590),f'made film, {lo} to {hi} nm, seen by a sister camera, tilted 25 degrees, a quarter white light laid over it',font=FN(27,1),fill=DIM,anchor='ls')
    q_=e[m&(r>.05)]; d.text((1240,y+590),f'every 10 nm. Broad: the truth. Thin amber: read back. Median {np.median(q_):+.0f} nm, nine in ten within {np.percentile(abs(q_),90):.0f} nm',font=FN(27,1),fill=DIM,anchor='ls'); y+=660
pg.save(O+'out/known-film.jpg',quality=92)
