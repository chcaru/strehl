"""Plate two: the whole field. Tint = thickness where a glint shows it; hatched = colour that is refused as a thickness."""
from lib import *; from invert import *; from PIL import Image, ImageDraw, ImageFont
FN=lambda s,i=False: ImageFont.truetype('C:/Windows/Fonts/'+('constani' if i else 'constan')+'.ttf',s)
INK,DIM,LINE,AMB=(226,222,212),(150,147,140),(96,94,90),(222,170,92)
z=np.load(O+'tmp/film.npz'); c=np.load(O+'tmp/cam2.npy'); nm,n,M,sheet,wing,r=[z[k] for k in ('nm','n','M','sheet','wing','r')]
f=Film(); pair=lambda x: float(np.interp(np.interp(x,f.d,f.t)+2*np.pi,f.t+np.arange(len(f.t))*1e-9,f.d))
fu,fv=chroma(np.array([.78,.87,1.])); s=np.minimum(1,400/np.maximum(n,1)); C=np.stack([cv2.GaussianBlur(np.maximum(c[...,i],0)*s,(0,0),3) for i in range(3)],-1); u,v=chroma(C)
rim=cv2.distanceTransform(cv2.copyMakeBorder(wing.astype(np.uint8),0,0,1,1,cv2.BORDER_CONSTANT),2,5)[:,1:-1]>34
near=cv2.dilate(cv2.resize(sheet.astype(np.uint8),None,fx=.25,fy=.25,interpolation=0),cv2.getStructuringElement(2,(65,65))); near=cv2.resize(near,(M.shape[1],M.shape[0]),interpolation=0)>0
G=M&~near&(np.hypot(u-fu,v-fv)>.05)&rim; ov=np.zeros(M.shape,np.uint8); cv2.fillPoly(ov,[np.int32([(690,0),(1130,0),(1100,500),(1010,1000),(930,1210),(820,1240),(700,930)])*2],1); G&=ov==0     # the overlap: two films at one address
G=cv2.morphologyEx(G.astype(np.uint8),cv2.MORPH_OPEN,np.ones((7,7),np.uint8)); k,l,st,ce=cv2.connectedComponentsWithStats(G); G=np.isin(l,1+np.flatnonzero(st[1:,4]>220)); np.save(O+'tmp/G.npy',G)
print('glints cover %.2f %% of the wings; nm 5 50 95'%(100*G.sum()/wing.sum()),np.percentile(nm[G],[5,50,95]).round(0),'pixels too pure by .15 for turn 1,2,3',[(z['b'][G][:,i]<-.15).mean().round(3) for i in range(3)])
y,x=np.mgrid[:M.shape[0],:M.shape[1]]
for name,(x0,y0,x1,y1) in {'left, along the thick spot':(1540,2660,1640,2860),'right, along the thick spot':(2770,3050,2860,3560),'left, low':(1360,3300,1480,3520)}.items():
    q=G&(x>=x0)&(x<x1)&(y>=y0)&(y<y1); print(name,q.sum(),np.percentile(nm[q],[25,50,75]).round(0) if q.any() else '')
ramp=np.array([(74,44,20),(128,78,28),(186,120,44),(226,170,92),(246,216,160),(255,246,226)],float)/255; lo,hi=155,250
t=np.clip((nm-lo)/(hi-lo),0,1)*(len(ramp)-1); i=np.minimum(t.astype(int),len(ramp)-2); tint=ramp[i]+(ramp[i+1]-ramp[i])*(t-i)[...,None]
g=1-np.exp(-np.maximum(n,0)/500); base=enc(np.repeat((g*.22)[...,None],3,2)*np.array([.95,1,1.06]))*wing[...,None]
a=cv2.GaussianBlur(cv2.dilate(G.astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32),(0,0),1)[...,None]; tn=np.where(np.isfinite(tint),tint,0); o=base*(1-a)+tn*a
K=.62; o=cv2.resize(o.astype(np.float32),None,fx=K,fy=K,interpolation=3); o=o[:int(4060*K),int(300*K):int(3010*K)]; H,W_=o.shape[:2]; pg=Image.new('RGB',(2000,2400)); im=Image.fromarray((np.clip(o,0,1)*255).astype(np.uint8)); sc=2090/H; sc=min(sc,1.0); print(o.shape)
im=im.resize((int(W_*2070/H),2070),Image.LANCZOS); kk=K*2070/H; ox,oy=40,140; pg.paste(im,(ox,oy)); d=ImageDraw.Draw(pg)
P=lambda X,Y:(ox+(X/2-300)*kk,oy+Y/2*kk)          # master pixels -> page
# hatch the sheet
hs=Image.new('L',pg.size); hd=ImageDraw.Draw(hs)
for q in range(-2400,2400,15): hd.line([(q,0),(q+2400,2400)],fill=150,width=2)
sm=cv2.resize((near&wing)[:4060,300:3010].astype(np.uint8)*255,im.size,interpolation=0); m=np.zeros((2400,2000),np.uint8); m[oy:oy+2070,ox:ox+im.width]=sm; pg.paste(Image.new('RGB',pg.size,(104,122,134)),(0,0),Image.fromarray(np.minimum(np.array(hs),m))); d=ImageDraw.Draw(pg)
d.text((60,88),'Where the wing says how thick it is',font=FN(60),fill=INK,anchor='ls'); d.line([(60,112),(1940,112)],fill=LINE)
RX=1430
def lab(X,Y,to,head,sub,col=DIM):
    p=P(X,Y); d.line([p,(to[0]-14,p[1] if abs(p[1]-to[1])<4 else to[1]-9)],fill=(170,167,160),width=2); d.rectangle([p[0]-5,p[1]-5,p[0]+5,p[1]+5],outline=INK,width=2); d.text(to,head,font=FN(31),fill=INK,anchor='ls')
    for j,s_ in enumerate(sub): d.text((to[0],to[1]+36+33*j),s_,font=FN(26,1),fill=col,anchor='ls')
np.save(O+'tmp/pageP.npy',np.array([ox,oy,kk]))
def med(X0,Y0,X1,Y1): q=G[Y0//2:Y1//2,X0//2:X1//2]; v=nm[Y0//2:Y1//2,X0//2:X1//2][q]; m_=float(np.median(v)); return '%d or %d nm'%(round(m_),round(pair(m_)))
a1=med(5500,6050,5740,7150); a2=med(4180,3850,4520,4350); print('stigma R',a1,'streak',a2,'stigma L',med(3060,5250,3300,5760),med(2560,6650,2930,7000),'L strip',med(2650,5500,2950,6500))
lab(4440,3990,(RX,900),'Thinnest in the open cells',[a2,'the furrow of the first plate'])
lab(5640,6400,(1450,oy+6400/2*kk+9),'Thickest by the dull spot',[a1,'and '+med(2560,6650,2930,7000).replace(' nm','')+' on the','left wing, at the same place'])
lab(2690,1500,(RX,400),'The great blue sheet: refused',['its colour ignores the cells, runs on','across the veins, and ends in a rainbow','that one film does not give. Probably','the light, and not the wing'],AMB)
x0,y0,wd=RX,1960,440
for j in range(wd): v=lo+(hi-lo)*j/wd; tt=(v-lo)/(hi-lo)*(len(ramp)-1); i=min(int(tt),len(ramp)-2); d.line([(x0+j,y0),(x0+j,y0+26)],fill=tuple(int(q*255) for q in ramp[i]+(ramp[i+1]-ramp[i])*(tt-i)))
for v in (160,190,220,250): X=x0+wd*(v-lo)/(hi-lo); d.line([(X,y0+26),(X,y0+36)],fill=DIM); d.text((X,y0+62),str(v),font=FN(25),fill=INK,anchor='ms'); d.text((X,y0+94),str(round(pair(v))),font=FN(25),fill=INK,anchor='ms')
d.text((x0,y0-16),'nanometres: one row or the other',font=FN(26,1),fill=DIM,anchor='ls')
d.text((x0,y0+142),'grey: no glint there, so nothing is said',font=FN(26,1),fill=DIM,anchor='ls')
d.line([(60,2322),(1940,2322)],fill=LINE); d.text((60,2364),'Grey picture: captured. Tint, hatching, words: computed and drawn. Read as a film of chitin in air. No scale on record. One lamp, one pose.',font=FN(24,1),fill=DIM,anchor='ls')
pg.save(O+'out/wing-map-2400.jpg',quality=93)
