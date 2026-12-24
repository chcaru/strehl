from lib import *
import subprocess
from PIL import Image, ImageDraw, ImageFont
Ft=lambda s:ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',s); O=W+'out/'; R={n:np.load(M+'f'+n+'.npy',mmap_mode='r') for n in 'HSBP'}
white,grey,amber=(232,232,226),(140,140,136),(222,164,64)
C=[((2290,3950),'a crumb, a fibre and pits on the wing case. Crumb gone, pits stay. The film along the fibre shines and stays'),((2330,1840),'dust on the flank of the shield, no place typed'),((3180,2360),'WRONG: where a fibre hid the mirror, the mirror light has a dark hole; the pale film beside it stays'),((2720,5350),'WRONG: orange skin in the seam is matte and is taken for dust')]
w,h=784,500; im=Image.new('RGB',(2400,70+len(C)*(h+62)),(0,0,0)); d=ImageDraw.Draw(im)
for i,t in enumerate(('As captured','Mirror light alone','Captured, crumbs taken off')): d.text((12+i*(w+12),16),t,font=Ft(32),fill=white)
for j,((x,y),t) in enumerate(C):
    yy=70+j*(h+62)
    for i,n in enumerate('HSP'): im.paste(Image.fromarray(u8(tone(np.asarray(R[n][y:y+h,x:x+w])))),(12+i*(w+12),yy))
    d.text((12,yy+h+10),t+f'   [x {x}, y {y}; full size]',font=Ft(24),fill=grey)
im.save(O+'two-lights-full-size.jpg',quality=93)
# film
X0,X1,Y0,Y1=100,6236,620,8860; wd=1072; hd=1440; S,B=(cv2.resize(np.ascontiguousarray(R[n][Y0:Y1,X0:X1]),(wd,hd),interpolation=cv2.INTER_AREA) for n in 'SB')
fps=30; T=[]; st=lambda n,a,b:[a+(b-a)*(.5-.5*np.cos(np.pi*i/n)) for i in range(n)]
T=[-1]*25+st(60,-1,0)+[0]*20+st(75,0,1)+[1]*30+st(90,1,-1); f=wd/12
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1600','-r',str(fps),'-i','-','-c:v','libx264','-preset','slow','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',O+'dial.mp4'],stdin=subprocess.PIPE); keep=[]
for i,t in enumerate(T):
    a=np.cos(np.pi/2*max(t,0))**2; b=1+min(t,0); g=10*2**(1.1*max(t,0)); q=tone(S*a+B*b,g); q=np.clip(q+.3*(q-cv2.GaussianBlur(q,(0,0),.7)),0,1)
    F=Image.new('RGB',(1080,1600),(0,0,0)); F.paste(Image.fromarray(u8(q)),(4,0)); d=ImageDraw.Draw(F); y=1490; x=lambda t:int(540+t*430)
    d.line((x(-1),y,x(1),y),fill=grey)
    for v in np.linspace(-1,1,25): d.line((x(v),y,x(v),y-(16 if abs(v*12)%6<.01 else 8)),fill=grey)
    d.line((x(t),y-34,x(t),y+6),fill=amber,width=3)
    for v,s,an in ((-1,'mirror light alone','la'),(0,'as captured','ma'),(1,'fully crossed','ra')): d.text((x(v),y+18),s,font=Ft(28),fill=white if abs(v-t)<.12 else grey,anchor=an)
    d.text((x(-1),y+62),'left of the middle: no polariser reaches it.  right: the polariser turned after the capture (computed)',font=Ft(21),fill=grey)
    p.stdin.write(F.tobytes())
    if i in (5,55,95,142,185): keep.append(F.resize((480,711)))
p.stdin.close(); p.wait(); q=Image.new('RGB',(2400,711)); [q.paste(k,(i*480,0)) for i,k in enumerate(keep)]; q.save(O+'dial-frames.jpg',quality=92)
