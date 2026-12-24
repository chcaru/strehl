import sys;sys.path.insert(0,'code'); import json
exec(open('code/pics2.py').read().split('P=[look(m)')[0])
from PIL import Image,ImageDraw,ImageFont
F=lambda s,l=False:ImageFont.truetype('C:/Windows/Fonts/segoeui%s.ttf'%('l' if l else ''),s); INK,DIM,AMB,RULE=(232,232,228),(150,152,150),(214,164,60),(70,72,72)
# 1 the wings
P=[look(m),look(u*eu,dark=40),look(l*el,dark=40)]; cr=(slice(1240,2560),slice(232,1016)); w=784; gap=24; top=190; bot=70
im=Image.new('RGB',(2400,top+1320+bot)); d=ImageDraw.Draw(im)
for i,(p,t,s,c) in enumerate(zip(P,('Together','The upper wing alone','The lower wing alone'),('The merge: one answer a pixel.','COMPUTED from 151 planes.','COMPUTED from 151 planes.'),(DIM,AMB,AMB))):
    x=i*(w+gap); im.paste(Image.fromarray(p[cr]),(x,top)); d.text((x+4,78),t,font=F(44,True),fill=INK); d.text((x+4,138),s,font=F(24),fill=c); d.line([(x,top-12),(x+w,top-12)],fill=RULE,width=1)
d.text((4,10),'Two transparent wings that cross, peeled apart by focus',font=F(34,True),fill=DIM)
d.text((4,top+1320+18),'Full size, one pixel for one. Smooth light that no plane can tell apart is left out of both computed wings. Dark spots and coloured halos beside glints are faults of the method.',font=F(24),fill=DIM)
im.save('out/peel-wings.jpg',quality=93); print(im.size)
# 2 the known answer
z=np.load('out/known2-13.npz'); r=json.load(open('out/known2.json'))['13']; s=768
wb=[look(rgb(np.maximum(z[k],0))-30,dark=40) for k in('TU','TL','St','U','L','fu')]
im=Image.new('RGB',(2400,150+2*(s+70)+330)); d=ImageDraw.Draw(im); d.text((4,14),'The known answer: planes of one wing added to planes of the other, then peeled',font=F(44,True),fill=INK)
d.text((4,84),'Two places where one wing stands alone, %.0f planes apart, summed plane by plane. Real blur, real noise, real glints; the truth is the engine\'s own merge of each before the sum.'%r['gap'],font=F(24),fill=DIM)
T=('Truth, upper','Truth, lower','The sum, merged the usual way','Peeled, upper','Peeled, lower','The sum, one plane at the upper')
for i,p in enumerate(wb):
    x=(i%3)*(s+48); y=150+(i//3)*(s+70); d.text((x+4,y+8),T[i],font=F(28),fill=AMB if i in(3,4) else INK); im.paste(Image.fromarray(cv2.resize(p,(s,s),interpolation=cv2.INTER_LANCZOS4)),(x,y+52))
y=150+2*(s+70)+10; d.line([(0,y),(2400,y)],fill=RULE,width=1); d.text((4,y+10),'Share of the lower wing\'s detail left in the upper wing\'s picture, by size of detail (px)',font=F(28),fill=INK)
S=('0 to 1','1 to 2','2 to 4','4 to 8','8 to 16','16 to 32','32 to 64')
for j,t in enumerate(S): d.text((900+j*210,y+58),t,font=F(26),fill=DIM)
for i,(k,t) in enumerate((('stacker upper','merged the usual way'),('focus alone upper','one plane at the surface'),('peel upper','peeled'))):
    yy=y+100+i*54; d.line([(0,yy-6),(2400,yy-6)],fill=(40,42,42),width=1); d.text((4,yy),t,font=F(28),fill=AMB if i==2 else INK)
    for j,v in enumerate(r[k]): d.text((900+j*210,yy),'%.0f %%'%(100*abs(v[1])),font=F(28),fill=AMB if i==2 else INK)
im.save('out/known-answer.jpg',quality=92); print(im.size)
