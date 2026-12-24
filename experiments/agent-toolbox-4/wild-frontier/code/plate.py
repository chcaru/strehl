import sys
sys.path.insert(0,'G:/strehl-work/tb4-wild-frontier/code')
from sim import *; from film import text
G=np.load('G.npy'); r=np.radians
def patch(E,x0,y0,w,h,pp,arcs,colour):
    """a window of the sheet, seen from E: same sums, only the frame moved"""
    k=(np.abs(G[:,36,0]-x0)<w/pp/2+14)&(np.abs(G[:,36,1]-y0)<h/pp/2+10); g=G[k]
    q,ok,t=glints(g,E); d=z['d'][k]; b=z['b'][k]; ln=np.clip(d*8/1200*1.2,.10,.5); ss=2
    X=lambda p:np.c_[(w/2+(p[:,0]-x0)*pp),(h/2-(p[:,1]-y0)*pp)]*ss
    im=np.zeros((h*ss,w*ss,3),'f4')
    for c in g:
        o=np.zeros(im.shape[:2],'u1'); 
        break
    lay=np.zeros(im.shape[:2],'f4')
    for i in range(0,len(g),12):
        o=np.zeros(im.shape[:2],'u1'); cv2.polylines(o,[(X(c)*16).astype(np.int32) for c in g[i:i+12]],False,255,ss,cv2.LINE_AA,4); lay=np.maximum(lay,o/255.)
    im+=lay[...,None]*arcs
    col=tint(q)*.92+.08 if colour else np.ones((len(q),3))
    for j in np.nonzero(ok)[0]:
        a,c=X(q[j:j+1]-t[j:j+1]*ln[j]),X(q[j:j+1]+t[j:j+1]*ln[j]); o=np.zeros_like(im)
        x,y=int(a[0,0]),int(a[0,1])
        if -20<x<w*ss+20 and -20<y<h*ss+20:
            cv2.line(im,tuple(int(v*16) for v in a[0]),tuple(int(v*16) for v in c[0]),tuple(float(v) for v in col[j]*2.2*b[j]),int(3.5*ss),cv2.LINE_AA,4)
    im=im+cv2.GaussianBlur(im,(0,0),7*ss)*.7+cv2.GaussianBlur(im,(0,0),2.2*ss)*.5
    im=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
    return (np.clip(1-np.exp(-1.4*im),0,1)**.5*255).astype('u1')[...,::-1].copy()
P=np.zeros((2400,1800,3),'u1')
P[150:1790,20:1250]=frame(G,eye(0),1230,1640,5.75,1.,arcs=.014,gain=1.5)
sm=lambda e,c,a,g:frame(G,e,470,520,1.72,c,arcs=a,gain=g)
for i,(e,c,a,g) in enumerate([(eye(0),0,.12,1e-6),(eye(r(-13)),0,0,1.3),(eye(r(13)),0,0,1.3)]): P[150+i*547:670+i*547,1300:1770]=sm(e,c,a,g)
for i,a in enumerate((-13,0,13)): P[1850:2270,48+i*576:600+i*576]=patch(eye(r(a)),-22,38,552,420,16.,.05,1); cv2.rectangle(P,(48+i*576,1850),(600+i*576,2270),(60,58,55),1)
P=text(P,'A beetle cut in light',(48,78),46,(214,216,218)); P=text(P,'COMPUTED FROM THE CAPTURE. NO SHEET IS CUT YET',(1752,78),23,(150,154,158),'rs')
P=text(P,'9,000 grooves in a black sheet, 200 x 270 mm. Each shines at one point only, and that point moves with the eye.',(48,122),25)
for i,s in enumerate(('the bare sheet: 118 m of groove','the eye 13° to the left','the eye 13° to the right')): P=text(P,s,(1535,690+i*547),22,anchor='ms')
P=text(P,'under a clear film that carries the colours; one small lamp, 45° above',(635,1800),22,anchor='ms')
for i,s in enumerate(('eye left','eye in front','eye right')): P=text(P,s,(48+i*576,2302),22)
P=text(P,'34 mm of the left wing case, three times. The grooves stay where they are; the glints walk along them.',(48,2352),25)
cv2.imwrite('../cut-in-light-2400.jpg',P,[1,90])
# crossed eyes: the right eye's picture on the left
W=900;pair=np.zeros((1240,1840,3),'u1'); E=lambda s:np.array([s*32.,0,DIST])
a=frame(G,E(1),W,1180,4.2,1.,arcs=0,gain=1.4); b=frame(G,E(-1),W,1180,4.2,1.,arcs=0,gain=1.4)
pair[:1180,10:910]=a; pair[:1180,930:1830]=b
pair=text(pair,'Cross your eyes until three beetles stand side by side: the middle one hangs behind the frame.   COMPUTED',(920,1215),25,anchor='ms')
cv2.imwrite('../cut-in-light-crossed-eyes.jpg',pair,[1,90])
