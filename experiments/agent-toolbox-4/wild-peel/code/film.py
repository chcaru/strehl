"""The film: the merge, a walk through the real planes, the two wings drawn apart. python film.py name"""
import sys;sys.path.insert(0,'code'); import subprocess,os
exec(open('code/pics2.py').read().split('P=[look(m)')[0])
from PIL import Image,ImageDraw,ImageFont
T=slice(1240,2560); CW,CH=1024,1440; f1=ImageFont.truetype('C:/Windows/Fonts/segoeuil.ttf',34); f2=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
m_,u_,l_=[a[T].copy() for a in (m,u*eu,l*el)]; A=np.load('store/dfly-L0.npy',mmap_mode='r'); gt=gr[T]
def frame(pic,a,b,k=None,bar=None):
    c=np.zeros((CH,CW,3),np.uint8); c[120:]=pic; im=Image.fromarray(c); d=ImageDraw.Draw(im)
    d.text((28,18),a,font=f1,fill=(232,232,228)); d.text((28,70),b,font=f2,fill=(150,152,150)); d.line([(28,108),(996,108)],fill=(70,72,72),width=1)
    if bar is not None:
        x=lambda q:560+(q-56)/(120-56)*436
        for q in range(60,121,10): d.line([(x(q),92),(x(q),108)],fill=(110,112,110),width=1)
        for q,t in ((74,'lower'),(105,'upper')): d.line([(x(q),80),(x(q),108)],fill=(214,164,60),width=1); d.text((x(q)+4,66),t,font=f2,fill=(214,164,60))
        d.line([(x(bar),76),(x(bar),108)],fill=(240,240,240),width=3)
    return np.asarray(im)
def shifted(a,s):
    M_=np.float32([[1,0,s],[0,1,-s*.12]]); return cv2.warpAffine(a,M_,(a.shape[1],a.shape[0]),flags=cv2.INTER_LINEAR)
ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%(CW,CH),'-r','24','-i','-','-c:v','libx264','-preset','slow','-crf','23','-maxrate','3000k','-bufsize','6000k','-pix_fmt','yuv420p','-movflags','+faststart','out/peel.mp4'],stdin=subprocess.PIPE)
N=0; keep={}
def put(fr,n=1,name=None):
    global N
    if name: keep[name]=fr
    for _ in range(n): ff.stdin.write(fr.tobytes()); N+=1
M0=look(m_); sl=look(l_,dark=40); su=look(u_,dark=40)
put(frame(M0,'Two wings, one answer a pixel','The merge. The upper wing lies over the lower, and both are clear.'),60,'merge')
for k in list(range(58,118)):                                                     # captured planes, nothing computed but the tone
    p=np.asarray(A[k,y0+1240:y0+2560,x0:x0+CW],np.float32); put(frame(look(rgb(p)-gt,dark=30),'Walk through the planes','Captured plane %d of 151. One wing comes into focus, then the other.'%(k+1),bar=k),3,'plane%d'%k if k in(74,105) else None)
put(frame(M0,'Two wings, one answer a pixel','The merge. The upper wing lies over the lower, and both are clear.'),24)
e=lambda t:t*t*(3-2*t)
TT=slice(800,2560); mU,mL=(u*eu)[TT],(l*el)[TT]
def both_at(t):                                                                   # t 0..1: the view widens and the upper wing is drawn aside
    c=np.zeros((1760,1365,3),np.float32); c[:,:1024]=mL; s=int(round(341*t)); c[:,s:s+1024]+=mU; r=look(c,dark=40)
    h=int(1320+440*t); ww=int(round(1024+341*t)); return cv2.resize(r[1760-h:,:ww],(CW,1320),interpolation=cv2.INTER_AREA)
for i in range(16): t=e((i+1)/16); put(frame((M0*(1-t)+both_at(0)*t).astype(np.uint8),'Peeled apart','Computed from all planes: two pictures, one for each wing.'))
for i in range(72): put(frame(both_at(e((i+1)/72)),'Peeled apart','COMPUTED AND MOVED. The upper wing is drawn aside; the lower lies whole beneath.'))
put(frame(both_at(1.),'Peeled apart','COMPUTED AND MOVED. The upper wing is drawn aside; the lower lies whole beneath.'),50,'apart')
for i in range(12): t=(i+1)/12; put(frame((both_at(1.)*(1-t)+sl*t).astype(np.uint8),'The lower wing alone','COMPUTED. What lay under the upper wing.'))
put(frame(sl,'The lower wing alone','COMPUTED. What lay under the upper wing.'),50,'lower')
for i in range(12): t=(i+1)/12; put(frame((sl*(1-t)+su*t).astype(np.uint8),'The upper wing alone','COMPUTED. Nothing shines through it now.'))
put(frame(su,'The upper wing alone','COMPUTED.'),50,'upper')
for i in range(12): t=(i+1)/12; put(frame((su*(1-t)+M0*t).astype(np.uint8),'Two wings, one answer a pixel','The merge.'))
ff.stdin.close(); ff.wait(); print(N/24,'s',os.path.getsize('out/peel.mp4')/2**20,'MB')
sheet=np.hstack([cv2.resize(keep[q],(400,562),interpolation=cv2.INTER_AREA) for q in ('merge','plane74','plane105','apart','lower','upper')]); save('out/film-frames.jpg',sheet,90)
