"""Plate: a glint in one furrow as a map of heights. Photograph: captured, toned. Lines, words, chart: drawn, computed."""
from cells import *; from PIL import Image, ImageDraw, ImageFont
from skimage.measure import find_contours
FN=lambda s,i=False: ImageFont.truetype('C:/Windows/Fonts/'+('constani' if i else 'constan')+'.ttf',s)
INK,DIM,LINE,AMB=(226,222,212),(150,147,140),(96,94,90),(222,170,92)
c,C,op,dist=window(5.); f=Film(); d,b,r=f.orders(C,3); nm=d[...,0]; M=good(C,op); k=cv2.morphologyEx(M.astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9),np.uint8)); _,l,st,_=cv2.connectedComponentsWithStats(k); M=np.isin(l,1+np.flatnonzero(st[1:,4]>1500)); np.save(O+'tmp/cellsM.npy',M)
def tone(c,p=900.,k=1.): n=np.maximum(c.max(-1,keepdims=True),0); return enc(np.maximum(c,0)/(n+1e-3)*(1-np.exp(-n/p*1.4))*k)
S=2.33; h,w=nm.shape; Wd,Hd=2000,2400; pg=Image.new('RGB',(Wd,Hd)); SS=2
im=lambda a,s: Image.fromarray((np.clip(cv2.resize(a.astype(np.float32),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC if s>1 else 3),0,1)*255).astype(np.uint8))
big=im(tone(c,k=.30),S*SS); dr=ImageDraw.Draw(big); T1=np.arange(120,300.); pair=lambda x: float(np.interp(np.interp(x,f.d,f.t)+2*np.pi,f.t+np.arange(len(f.t))*1e-9,f.d))
nmv=np.where(M&(dist>3.5),nm,np.nan); lab=[]
for lv in range(150,260,5):
    main=lv%10==0
    for q in find_contours(nmv,lv):
        if len(q)<(24 if main else 34): continue
        q=cv2.GaussianBlur(q.astype(np.float32).reshape(-1,1,2),(1,9),0,sigmaY=2).reshape(-1,2) if len(q)>12 else q; pts=[((x+.5)*S*SS,(y+.5)*S*SS) for y,x in q]; dr.line(pts,fill=AMB if main else (176,138,82),width=4 if main else 2)
        if main and len(q)>70: lab.append((len(q),lv,pts))
used=[]
for ln,lv,pts in sorted(lab,reverse=True):
    for i in range(len(pts)//4,len(pts),max(len(pts)//12,1)):
        x,y=pts[i]; t='%d | %d'%(lv,round(pair(lv))); 
        if all(abs(x-a)>250 or abs(y-e)>62 for a,e in used) and 130<x<big.width-130 and 40<y<big.height-40:
            tw=dr.textlength(t,font=FN(38)); dr.rectangle([x-tw/2-8,y-21,x+tw/2+8,y+21],fill=(8,8,9)); dr.text((x,y),t,font=FN(38),fill=INK,anchor='mm'); used.append((x,y)); break
big=big.resize((int(w*S),int(h*S)),Image.LANCZOS); BX,BY=60,150; pg.paste(big,(BX,BY)); D_=ImageDraw.Draw(pg); bw,bh=big.size; D_.rectangle([BX-1,BY-1,BX+bw,BY+bh],outline=LINE)
RX=BX+bw+60; RW=Wd-60-RX
D_.text((BX,88),'Heights of a film',font=FN(66),fill=INK,anchor='ls'); D_.text((Wd-60,88),'dragonfly, right wing, one furrow between two long veins',font=FN(30,1),fill=DIM,anchor='rs')
D_.line([(BX,112),(Wd-60,112)],fill=LINE)
# the same window as captured
s2=(RW-40)/2/w; a=im(tone(c),s2*1.0); pg.paste(a,(RX,BY)); D_.rectangle([RX-1,BY-1,RX+a.width,BY+a.height],outline=LINE); D_.text((RX,BY+a.height+34),'the same place, as captured',font=FN(27,1),fill=DIM,anchor='ls')
# where it is
q=np.load(O+'tmp/cam2.npy',mmap_mode='r')[::4,::4]; wg=np.load(O+'tmp/film.npz')['wing'][::4,::4]; o=im(tone(np.array(q)*wg[...,None],600.)[:940,90:790],(RW-40)/2/700); ox=RX+a.width+40; pg.paste(o,(ox,BY)); s3=o.width/700
D_.rectangle([ox+((X0/8)-90)*s3,BY+Y0/8*s3,ox+((X1/8)-90)*s3,BY+Y1/8*s3],outline=AMB,width=3); D_.text((ox,BY+o.height+34),'where it lies on the wings',font=FN(27,1),fill=DIM,anchor='ls')
# chart: thickness against distance from the nearest vein; both readings on one axis
cy=BY+a.height+112; ch=430; X=lambda v: RX+80+(RW-90)*v/60; Y=lambda v: cy+ch-ch*(v-100)/300
D_.text((RX,cy-26),'Thickness against the distance from the nearest vein, five cells',font=FN(29),fill=INK,anchor='ls')
for v in (100,200,300,400): D_.line([(X(0),Y(v)),(X(60),Y(v))],fill=(52,51,49)); D_.text((X(0)-14,Y(v)),str(v),font=FN(25),fill=DIM,anchor='rm')
D_.text((X(0)-14,Y(400)-34),'nm',font=FN(25,1),fill=DIM,anchor='rm') if False else None
ys,xs=np.mgrid[Y0:Y1,X0:X1]; SM=M&(ys>3880)&(ys<4340)&(xs>4215); mid=np.arange(6,60,3.)
for kk,col,nme in ((0,AMB,'first turn of colour'),(1,(170,200,214),'second turn')):
    z=[np.percentile(d[...,kk][SM&(dist>=e-1.5)&(dist<e+1.5)],[10,50,90]) for e in mid]; z=np.array(z)
    ov=Image.new('RGBA',pg.size); od=ImageDraw.Draw(ov); od.polygon([(X(e),Y(v)) for e,v in zip(mid,z[:,0])]+[(X(e),Y(v)) for e,v in zip(mid[::-1],z[::-1,2])],fill=col+(60,)); pg.paste(Image.alpha_composite(pg.convert('RGBA'),ov).convert('RGB')); D_=ImageDraw.Draw(pg)
    D_.line([(X(e),Y(v)) for e,v in zip(mid,z[:,1])],fill=col,width=4); D_.text((X(59),Y(z[-1,1])+(62 if kk==0 else 62)),nme+', nm',font=FN(27,1),fill=INK,anchor='rs'); print(nme,z[[0,-1]].round(0))
for v in (0,20,40,60): D_.text((X(v),cy+ch+30),str(v),font=FN(25),fill=DIM,anchor='ms')
D_.text((X(30),cy+ch+64),'pixels of the master from the vein; the band holds 8 places in 10',font=FN(25,1),fill=DIM,anchor='ms')
T=['A lamp mirrored in a thin film shows a colour that turns','with thickness: red, violet, blue, pale green. The film is','thicker beside each vein and thinnest in the middle of','the cell. A line joins places of equal thickness.','',
   'Each line carries two numbers in nanometres. One picture','in three colours cannot say which is true. A third turn is','ruled out: these colours are too pure for it.']
y=cy+ch+122
for t in T: D_.text((RX,y),t,font=FN(30),fill=INK,anchor='ls'); y+=40
y+=6
for t in ['Read as a film of chitin in air, lit within 45 degrees of the','eye (up to 12 % more if so). Pixels to micrometres: no','magnification on record. Not known: whether this film is','the whole membrane or a layer in it.']: D_.text((RX,y),t,font=FN(27,1),fill=AMB,anchor='ls'); y+=36
D_.line([(BX,Hd-78),(Wd-60,Hd-78)],fill=LINE); D_.text((BX,Hd-36),'Photograph: captured, 151 planes merged, toned, the ground\u2019s light taken off. Lines, numbers and chart: computed from its colour and drawn. Lines every 5 nm of the first number.',font=FN(24,1),fill=DIM,anchor='ls')
pg.save(O+'out/film-heights-2400.jpg',quality=93); print(pg.size,bw,bh,[ (x,round(pair(x))) for x in range(160,251,10)])
