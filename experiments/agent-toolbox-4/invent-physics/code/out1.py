"""python out1.py : the sheet of the two lights, the picture of the mirror light alone, the picture with the crumbs taken off, the crops, and the film of the dial."""
from lib import *
import subprocess
from PIL import Image, ImageDraw, ImageFont
Ft=lambda s:ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',s)
X0,X1,Y0,Y1=100,6236,620,8860; R={n:np.load(M+'f'+n+'.npy',mmap_mode='r')[Y0:Y1,X0:X1] for n in 'HSBP'}; O=W+'out/'
def small(a,wd): return cv2.resize(np.ascontiguousarray(a),(wd,round(wd*(Y1-Y0)/(X1-X0))),interpolation=cv2.INTER_AREA)
def sharp(p): return np.clip(p+.35*(p-cv2.GaussianBlur(p,(0,0),.7)),0,1)
def words(im,items):
    d=ImageDraw.Draw(im)
    for x,y,s,t,c in items: d.text((x,y),t,font=Ft(s),fill=c)
    return im
white,grey,amber=(232,232,226),(140,140,136),(222,164,64)
# sheet
w=776; p=[sharp(tone(small(R[n],w),g)) for n,g in (('H',10),('S',10),('B',22))]; h=p[0].shape[0]; im=np.zeros((h+300,2400,3)); 
for i,q in enumerate(p): im[60:60+h,18+i*(w+18):18+i*(w+18)+w]=q
im=Image.fromarray(u8(im)); T=[('As captured','harsh light: both kinds of light at once'),('Mirror light alone','what the crossed capture cannot see. Eyes, foot pads and dust are matte, and go out'),('Matte light alone','the crossed capture, 1.1 stops up. Dust, hairs, eyes, and a second colour of the metal')]
d=ImageDraw.Draw(im); it=[]
for i,(a,b) in enumerate(T):
    x=18+i*(w+18); d.line((x,h+100,x+w,h+100),fill=grey,width=1); it+=[(x,h+116,34,a,white)]
    l='' ; y=h+162
    for q in b.split():
        if d.textlength(l+q,font=Ft(24))>w-10: it.append((x,y,24,l,grey)); l=''; y+=32
        l+=q+' '
    it.append((x,y,24,l,grey))
it+=[(18,h+258,20,'Harsh = mirror + matte. Matte is measured on the animal\'s own eyes and foot pads, which shine as matte in both captures. Computed from two captures; toned; ground cut to black by an outline.',grey)]
words(im,it).save(O+'two-lights-2400.jpg',quality=93)
for n,f,g in (('S','mirror-light-2400',10),('P','crumbs-off-2400',10)):
    q=small(R[n],round(2400*(X1-X0)/(Y1-Y0))); save(O+f+'.jpg',sharp(tone(q,g)),94)
