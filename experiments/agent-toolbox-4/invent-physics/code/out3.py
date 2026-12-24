"""python out3.py : the plate of bent mirrors, and the film."""
from lib import *
import json, subprocess, tifffile
from PIL import Image, ImageDraw, ImageFont
Ft=lambda s:ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',s); O=W+'out/'; white,grey,amber,blue=(232,232,226),(140,140,136),(236,172,60),(120,186,255)
A=np.load(M+'stern.npy',mmap_mode='r'); K,h,w,_=A.shape; D=json.load(open(M+'stern-s.json'))
for d in D:
    d['gap']=float(np.hypot(*d['s'])); d['phi']=.5*np.arctan2(d['s'][1],d['s'][0]); d['m']=d['k0']+(d['k1']+d['k2'])/2
D.sort(key=lambda d:-d['gap']); pick=[]
for d in D:
    if d['iso']<.17 and all(np.hypot(d['x']-p['x'],d['y']-p['y'])>45 for p in pick): pick.append(d)
pick=pick[:9]; print([(round(d['gap'],1),d['x'],d['y'],round(d['iso'],2)) for d in pick])
m=tifffile.memmap('G:/strehl-work/qf-c27/masters/black-jewel-beetle/ring-floor-hits/master.tiff',mode='r')[3584:3584+2*h,4608:4608+2*w].astype(np.float32); sc=np.rot90(tone(np.maximum(m-.0009,0),6)**1.12); print(sc.shape)
def up(x,y): return 2*y+.5,2*(w-1-x)+.5
Hs,Ws=sc.shape[:2]; cw=1500; 
def patch(d,j,R=21,n=150):
    k=d['m']+j; k0=int(np.floor(k)); f=k-k0; q=(1-f)*np.asarray(A[k0][d['y']-R:d['y']+R+1,d['x']-R:d['x']+R+1])+f*np.asarray(A[k0+1][d['y']-R:d['y']+R+1,d['x']-R:d['x']+R+1])
    q=cv2.resize(np.rot90(q).copy(),(n,n),interpolation=cv2.INTER_CUBIC); return np.clip(q/np.percentile(q,99.7)*.92,0,1)**(1/2.2)
# the place: right part of the upright window, 1500 x 1300 at full size
x0,y0=Ws-1968+0,0; im=Image.new('RGB',(2400,3040),(0,0,0)); s=2352/Ws; big=cv2.resize(sc.astype(np.float32),(2352,int(Hs*s)),interpolation=cv2.INTER_CUBIC); top=int(300*s); H1=1500
im.paste(Image.fromarray(u8(big[top:top+H1])),(24,110)); d_=ImageDraw.Draw(im); d_.text((24,30),'Pits are bent mirrors',font=Ft(48),fill=white)
def line(X,Y,a,l,c): 
    dx,dy=np.sin(a)*l,-np.cos(a)*l                       # lying (cos, sin) stands up as (sin, -cos)
    for sgn in (1,-1): d_.line((X+sgn*dx*.35,Y+sgn*dy*.35,X+sgn*dx,Y+sgn*dy),fill=c,width=2)
for d in D:
    X,Y=up(d['x'],d['y']); X,Y=X*s+24,Y*s-top+110
    if not(130<Y<H1+90): continue
    l=14+17*d['gap']; line(X,Y,d['phi'],l,amber); line(X,Y,d['phi']+np.pi/2,l*.62,blue)
vis=[d for d in pick if 150<up(d['x'],d['y'])[1]*s-top+110<H1+70][:6]
for i,d in enumerate(vis):
    X,Y=up(d['x'],d['y']); X,Y=X*s+24,Y*s-top+110; d_.text((X+26,Y-50),str(i+1),font=Ft(34),fill=white)
J=(-14,-9,-6,-4,-2,-1,0,1,2,4,6,9,14); n=170; y=H1+190
for j,q in enumerate(J): d_.text((110+j*(n+6)+n/2,y-36),('+' if q>0 else '')+str(q),font=Ft(24),fill=grey,anchor='ma')
for i,d in enumerate(vis):
    d_.text((40,y+n/2-20),str(i+1),font=Ft(34),fill=white)
    for j,q in enumerate(J): im.paste(Image.fromarray(u8(patch(d,q,n=n))),(110+j*(n+6),y))
    y+=n+6
y+=14
for t in ("Each row: one pit's glint through focus; the number is the plane, counted from the middle of its two focal lines. The wall of a pit bends more one way than",
          'the other, so its glint is a line, and beyond focus a line at right angles to the first. Hairlines: amber, how the first line lies; blue, the second; longer = the two',
          'bends differ more. A round dent lit from the side gives two lines too, but all alike; here they follow the walls of the pits. All light captured; each small frame is',
          'lit to its own brightest point; the hairlines are drawn from the measurement.'):
    d_.text((40,y),t,font=Ft(26),fill=grey); y+=36
im=im.crop((0,0,2400,y+20)); im.save(O+'bent-mirrors-2400.jpg',quality=93); print(im.size)
# film
fps=30; seq=np.concatenate([np.full(8,-14.),-14*np.cos(np.linspace(0,np.pi,150)),np.full(8,14.),14*np.cos(np.linspace(0,np.pi,150))]); c=356
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1180','-r','30','-i','-','-c:v','libx264','-preset','slow','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',O+'bent-mirrors.mp4'],stdin=subprocess.PIPE)
for t in seq:
    F=Image.new('RGB',(1080,1180),(0,0,0)); d_=ImageDraw.Draw(F)
    for i,d in enumerate(pick): F.paste(Image.fromarray(u8(patch(d,t,n=c))),((i%3)*(c+6),(i//3)*(c+6)))
    x=lambda v:540+v*32; Y=1136; d_.line((x(-14),Y,x(14),Y),fill=grey)
    for v in range(-14,15): d_.line((x(v),Y,x(v),Y-(16 if v%7==0 else 8)),fill=grey)
    d_.line((x(t),Y-32,x(t),Y+6),fill=amber,width=3); d_.text((x(-14),Y+10),'nine glints, 29 captured planes through focus (blended between planes)',font=Ft(22),fill=grey); p.stdin.write(F.tobytes())
p.stdin.close(); p.wait()
