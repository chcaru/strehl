import sys; sys.path.insert(0,'code')
import numpy as np,cv2,tifffile,json,csv
from PIL import Image,ImageDraw,ImageFont
B='G:/strehl-work/qf-c27/masters/'
har=tifffile.memmap(B+'cyphogastra-night/ring-floor-hits/master.tiff',mode='r'); cro=tifffile.memmap(B+'cyphogastra-crossed/ring-floor-hits/master.tiff',mode='r')
fin=np.load('cy.npy',mmap_mode='r'); H,W=fin.shape[:2]; H0,W0=har.shape[:2]
def cut(m,x,y,r):
    x0,x1=x-r,x+r; s=np.asarray(m[max(x0,0):min(x1,H0),W0-y-r:W0-y+r],np.float32)[:,::-1].transpose(1,0,2); o=np.zeros((2*r,2*r,3),np.float32); a=max(0,-x0); o[:s.shape[0],a:a+s.shape[1]]=s; return o
def tone(b,g): return (np.clip(b/g,0,1)**(1/2.2)*255).astype('uint8')
def font(sz):
    f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',sz); f.set_variation_by_name('Light'); return f
# place, half size, words, which witness, shift of the crossed capture
Q=[(3160,3600,75,'the seam jumps aside','a crumb lay there: its cover moved the seam','h',(0,0)),
   (4472,1812,75,'a bite out of the knee','the merge has the skin: the outline cut it','h',(0,0)),
   (1914,5274,75,'a grey hem, torn','the haze left on by the outline','h',(0,0)),
   (3074,5850,75,'a smooth strip by the seam','the other light shows grain: the merge did it','c',(-6,0)),
   (3487,3300,75,'a small flat square','the other light shows grain: the merge did it','c',(-6,1))]
g=(196,194,186); dim=(150,148,142); amb=(226,158,64); CW,CH=1800,2190
I=Image.new('RGB',(CW,CH)); d=ImageDraw.Draw(I); m=44
# left: the animal, where I looked and what I found
aw=1010; k=aw/W; q=(cv2.resize((np.asarray(fin)>>8).astype('uint8'),(aw,int(H*k)),interpolation=cv2.INTER_AREA)*.55).astype('uint8'); I.paste(Image.fromarray(q),(m,m))
key=json.load(open('hunt/KEY-do-not-open.json'))['faults']; F=list(csv.DictReader(open('hunt/found-full.csv')))
for f in key:
    hit=any(np.hypot(int(z['x'])-f['x'],int(z['y'])-f['y'])<max(60,f['size']) for z in F); x,y=m+f['x']*k,m+f['y']*k
    if hit: d.rectangle((x-7,y-7,x+7,y+7),outline=(200,198,190),width=1)
    else: d.line((x-7,y-7,x+7,y+7),fill=(120,150,235),width=2); d.line((x-7,y+7,x+7,y-7),fill=(120,150,235),width=2)
X=m+aw+40; c=(CW-m-X-10)//2; Y=m
for i,(x,y,r,t,t2,w,(dx,dy)) in enumerate(Q):
    a=(fin[y-r:y+r,x-r:x+r]>>8).astype(np.float32); a=np.clip(a*(235/max(np.percentile(a.max(2),99),40)),0,255).astype('uint8') if i in(1,4) else a.astype('uint8')
    b=cut(har if w=='h' else cro,x+100+dx,y+604+dy,r); b=tone(b,np.percentile(b.max(2),98.5))
    for j,z in enumerate((a,b)): I.paste(Image.fromarray(cv2.resize(z,(c,c),interpolation=cv2.INTER_CUBIC)),(X+j*(c+10),Y))
    d.text((X,Y+c+5),f'{i+1}  {t}',font=font(25),fill=amb); d.text((X,Y+c+35),t2,font=font(20),fill=dim)
    u,v=m+x*k,m+y*k; d.rectangle((u-10,v-10,u+10,v+10),outline=amb,width=2); d.text((u+15,v-14),str(i+1),font=font(24),fill=amb)
    Y+=c+72
yb=m+int(H*k)+26; d.text((m,yb),'white: planted, found (18)     blue: planted, missed (6)     amber: real, 5',font=font(22),fill=dim)
# the table
yb+=62; d.text((m,yb),'24 faults were hidden in a copy, the key left unopened. What the eye found:',font=font(25),fill=g); yb+=46
kinds=['flat patch','false hue','repeated repair','step in light','crumb','fibre','coloured dot','speck on ground']
P=list(csv.DictReader(open('hunt/found-phone.csv')))
hd=lambda f,L:any(np.hypot(int(z['x'])-f['x'],int(z['y'])-f['y'])<max(60,f['size']) for z in L)
for q,(tt,L) in enumerate((('at full size: 18',F),('at 2,400 px: 8',P))):
    d.text((m+290+q*330,yb),tt,font=font(22),fill=g)
yb+=38
for n in kinds:
    d.text((m,yb),n,font=font(22),fill=dim)
    for q,L in enumerate((F,P)):
        for s,lv in enumerate(('weak','middle','strong')):
            f=[z for z in key if z['kind']==n and z['level']==lv][0]; x=m+290+q*330+s*64
            d.rectangle((x,yb+3,x+40,yb+21),outline=(120,118,112),width=1,fill=(200,198,190) if hd(f,L) else None)
    yb+=34
d.text((m+290,yb+2),'weak   middle  strong',font=font(18),fill=dim); d.text((m+620,yb+2),'weak   middle  strong',font=font(18),fill=dim)
yb+=48
for t in ('What it cannot see: a round patch a little too light, 0 of 3. In a second','trial, fainter ones in another view, 0 of 6. The finder wrote the hiding','program, so it knew the eight kinds. A clean hunt proves no clean picture.'): d.text((m,yb),t,font=font(22),fill=g); yb+=30
d.line((m,CH-112,CW-m,CH-112),fill=(90,90,86),width=1)
d.text((m,CH-98),'The finished picture, hunted at full size by an agent in 30 frames (1 was found in a blind trial after it). Left of each pair: the picture. Right: the witness, the merge under',font=font(21),fill=dim)
d.text((m,CH-68),'the same light (1 to 3) or the capture under crossed light (4, 5). 1 to 5 are 150 px wide; 2 and 5 are lifted to be seen. The picture is unchanged.',font=font(21),fill=dim)
I.save('hunt/hunt-2400.jpg',quality=93,subsampling=0)
