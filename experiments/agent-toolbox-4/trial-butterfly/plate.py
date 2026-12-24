"""One labelled plate. Every line of type is a row with its SOURCE: R a record, S read from the picture by the agent, O the owner's to give."""
from PIL import Image,ImageDraw,ImageFont
import numpy as np,tifffile
F=lambda n,s:ImageFont.truetype(f'C:/Windows/Fonts/{n}.ttf',s)
W,H=3400,2400; INK=(214,208,196); DIM=(132,128,120); RULE=(78,76,72); OPEN=(196,150,84)
im=Image.new('RGB',(W,H),(0,0,0)); d=ImageDraw.Draw(im)
pic=Image.open('v-velvet-2400.jpg'); X0=0; im.paste(pic,(X0,0)); k=2400/9504
P=lambda x,y:(X0+x*k,y*k)
serif,ital,sans,num=F('pala',46),F('palai',46),F('bahnschrift',25),F('bahnschrift',29)
C=1960                                                              # the column of type begins here
# parts: letter, words, where in the master (x,y), source
parts=[('a','antennae, both cut by the frame',(3490,170),'S'),('b','compound eye',(4660,480),'S'),('c','long hairs of the thorax',(5800,860),'S'),('d','legs, folded',(6010,2240),'S'),
       ('e','abdomen, under scales',(5650,4300),'S'),('f','long dark hairs behind the abdomen',(5330,6300),'S')]
wing=[('g','fore wing, cut by the frame',(1100,1180)),('h','hind wing, cut by the frame',(2010,5240))]
def spaced(x,y,t,f,c,s=5):
    for ch in t: d.text((x,y),ch,font=f,fill=c); x+=d.textlength(ch,font=f)+s
    return x
def slot(x,y,w,t): d.rectangle([x,y,x+w,y+62],outline=OPEN,width=2); d.text((x+18,y+16),t,font=sans,fill=OPEN)
slot(C,150,1240,'NAME OF THE ANIMAL: the owner\'s to give'); 
d.text((C,240),'“butterfly”',font=F('palai',92),fill=INK); d.text((C+470,292),'is all the record says: the name of a file',font=sans,fill=DIM)
d.line([C,390,W-200,390],fill=RULE,width=2)
ys=[450+i*62 for i in range(8)]
allp=[(a,b,p) for a,b,p,_ in parts]+wing
for (a,b,p),y in zip(allp,ys):
    d.text((C,y),a,font=ital,fill=INK); d.text((C+60,y),b,font=serif,fill=INK)
# leaders: short, level, to a letter just off the animal; wing letters stand on black velvet
for a,b,p,s in parts:
    x,y=P(*p); lx=dict(a=760,b=1330,c=1652,d=1652,e=1652,f=1652)[a]; ly=dict(a=60,b=30,c=y,d=y,e=y,f=y)[a]
    d.ellipse([x-5,y-5,x+5,y+5],outline=INK,width=2)
    if a=='b': d.line([x,y-5,x+150,ly+26],fill=INK,width=2); d.text((x+162,ly-4),a,font=ital,fill=INK)
    elif a=='a': d.line([x-5,y,x-70,y+0],fill=INK,width=2); d.text((x-102,y-34),a,font=ital,fill=INK)
    else: d.line([x+5,y,lx,y],fill=INK,width=2); d.text((lx+14,y-34),a,font=ital,fill=INK)
for a,b,p in wing: x,y=P(*p); d.text((x-12,y-32),a,font=F('palai',60),fill=INK)
# three insets, each a 384 px square of the master at full size
m=tifffile.memmap('v-velvet.tiff',mode='r'); n=384
ins=[('1',(2790,5350),'Violet lines across','orange scales'),('2',(1330,900),'Gold and green scales','against black ones'),('3',(5750,1130),'Hairs of the thorax','against the ground')]
Y=1010
d.line([C,Y-40,W-200,Y-40],fill=RULE,width=2)
for i,(t,(x,y),w1,w2) in enumerate(ins):
    c=(np.asarray(m[y-n//2:y+n//2,x-n//2:x+n//2])//257).astype(np.uint8); px=C+i*(n+44); im.paste(Image.fromarray(c),(px,Y)); d.rectangle([px-1,Y-1,px+n,Y+n],outline=RULE,width=1)
    d.text((px,Y+n+14),t,font=num,fill=INK); d.text((px+34,Y+n+16),w1,font=sans,fill=INK); d.text((px+34,Y+n+48),w2,font=sans,fill=INK)
    a,b=P(x-n/2,y-n/2); a2,b2=P(x+n/2,y+n/2); d.rectangle([a,b,a2,b2],outline=INK,width=2); d.text((a2+8,b-6),t,font=num,fill=INK)
d.text((C,Y+n+100),f'Insets at full size, {1/k:.2f} times the picture at the left. The squares there show their places.',font=sans,fill=DIM)
# facts
fy=1600; d.line([C,fy-24,W-200,fy-24],fill=RULE,width=2)
rows=[('R','Focus','99 planes, four shots each, sensor shifted between shots'),('R','Highlights','shorter shots at every second plane, laid in where the light was too strong'),('R','Camera','ILCE-7CR, ISO 100; lens by its profile: 100 mm with a 2x teleconverter'),
      ('R','Master','6,336 × 9,504 px; merged by Strehl 0.1.0-alpha.6'),('S','View','head up, legs towards the viewer; the frame cuts all four sides'),
      ('R','Light','mixed: planes merged, blur restored. Developed by Strehl; over it, by an agent:'),('R','','blacks deepened, seven soft pools of light. 0.3 % of the frame cut to black. 0 % drawn')]
import grade; grade.maps(grade.SET['velvet']); cut=grade.maps.cut*100
for s,a,b in rows:
    b=b.replace('0.3 %',f'{cut:.2f} %'); d.text((C,fy),a.upper(),font=sans,fill=DIM); d.text((C+190,fy),b,font=sans,fill=INK); d.text((W-190,fy),s,font=sans,fill=DIM); fy+=44
fy+=16
for t in ('SCALE BAR: no record holds a scale; the owner\'s to measure','PLACE, DATE AND COLLECTOR: the owner\'s to give'): slot(C,fy,1240,t); fy+=80
d.text((C,H-170),'R  from a record: the merge\'s own log, the file, the program of this picture',font=sans,fill=DIM)
d.text((C,H-132),'S  read from the picture by the agent, as are the names a to h; nobody has checked them',font=sans,fill=DIM)
d.text((C,H-94),'Amber frames are empty: the owner\'s to give',font=sans,fill=OPEN)
im.save('plate.png'); im.resize((2400,round(2400*H/W)),Image.LANCZOS).save('plate-2400.jpg',quality=94); print('cut',cut)
