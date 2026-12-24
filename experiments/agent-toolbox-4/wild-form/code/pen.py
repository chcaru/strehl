"""A small pen: a page at twice its size, hairlines, two faces of type (EB Garamond for names, Barlow Condensed for facts)"""
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
F='C:/strehl-scratch/impl/tb3-plate-and-motion/fonts/'
FACE=dict(name=F+'ebgaramond-EBGaramond_wght.ttf',nameI=F+'ebgaramond-EBGaramond-Italic_wght.ttf',fact=F+'barlowcondensed-BarlowCondensed-Regular.ttf',factM=F+'barlowcondensed-BarlowCondensed-Medium.ttf')
INK=(232,228,214); DIM=(150,147,138); FAINT=(92,90,85); GREEN=(120,220,170)
class Page:
    def __init__(s,w,h,k=2): s.k=k; s.a=np.zeros((h*k,w*k,3),'f4'); s.w,s.h=w,h; s.cov=None
    def photo(s,img,M):
        """img: float 0..1 as shown; M: 2x3 from page (final px) to the image's px. Added where the page is black"""
        k=s.k; T=np.array(M,float); T=np.c_[T[:,:2]/k,T[:,2]+T[:,:2]@[.5/k-.5,.5/k-.5]]
        z=np.sqrt(abs(np.linalg.det(T[:,:2]))); src=img
        if z>1: src=cv2.GaussianBlur(img,(0,0),.42*np.sqrt(z*z-1)) if z>1.02 else img
        s.a=np.maximum(s.a,cv2.warpAffine(src.astype('f4'),T,(s.w*k,s.h*k),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP).clip(0,1))
    def lines(s,L,col=INK,wd=1.,al=1.,closed=False):
        """hairlines; L a list of lines, each n x 2 in page px. wd in final px"""
        k=s.k; m=np.zeros(s.a.shape[:2],'u1'); q=max(1,int(round(wd*k)))
        for l in L:
            l=np.asarray(l,float); l=l[np.isfinite(l).all(1)]
            if len(l)>1: cv2.polylines(m,[np.round((l+.5)*k*16-8).astype(np.int64).clip(-10**6,10**6).astype(np.int32)],closed,255,q,cv2.LINE_AA,4)
        a=(m.astype('f4')/255*al)[...,None]; s.a=s.a*(1-a)+np.array(col,'f4')/255*a
    def dash(s,l,col=INK,wd=1.,al=1.,on=6,off=5):
        l=np.asarray(l,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(l,axis=0),axis=1))]; out=[]
        for t in np.arange(0,d[-1],on+off):
            u=np.linspace(t,min(t+on,d[-1]),5); out.append(np.stack([np.interp(u,d,l[:,i]) for i in (0,1)],1))
        s.lines(out,col,wd,al)
    def dots(s,P,r=2.,col=INK,al=1.,ring=False,wd=1.):
        k=s.k; m=np.zeros(s.a.shape[:2],'u1')
        for q in P: cv2.circle(m,tuple(np.round((np.asarray(q)+.5)*k*16-8).astype(int).tolist()),int(r*k*16),255,int(max(1,round(wd*k))) if ring else -1,cv2.LINE_AA,4)
        a=(m.astype('f4')/255*al)[...,None]; s.a=s.a*(1-a)+np.array(col,'f4')/255*a
    def word(s,x,y,t,size=22,face='fact',col=INK,anchor='ls',al=1.,track=0,wght=None):
        k=s.k; f=ImageFont.truetype(FACE[face],int(size*k))
        if face.startswith('name'):
            try: f.set_variation_by_axes([wght or 420])
            except Exception: pass
        if track:
            w=sum(f.getlength(c)+track*k for c in t)-track*k; x0=x*k-(w if anchor[0]=='r' else w/2 if anchor[0]=='m' else 0)
        m=Image.new('L',(s.w*k,int(size*k*2.4)),0); d=ImageDraw.Draw(m); by=int(size*k*1.5)
        if track:
            for c in t: d.text((x0,by),c,font=f,fill=255,anchor='l'+anchor[1]); x0+=f.getlength(c)+track*k
        else: d.text((x*k,by),t,font=f,fill=255,anchor=anchor)
        m=np.asarray(m,'f4')/255*al; y0=int(round(y*k))-by; a0=max(0,y0); a1=min(s.a.shape[0],y0+m.shape[0]); b=m[a0-y0:a1-y0,:,None]
        s.a[a0:a1]=s.a[a0:a1]*(1-b)+np.array(col,'f4')/255*b
        return f.getlength(t)/k
    def out(s): return (cv2.resize(s.a,(s.w,s.h),interpolation=cv2.INTER_AREA).clip(0,1)*255+.5).astype('u1')
    def save(s,p,q=93): cv2.imwrite(p,s.out()[...,::-1],[1,q] if p.endswith('jpg') else [])
def load(k,box=None):
    a=np.load(f'G:/strehl-work/tb4-invent-agent/{k}.npy',mmap_mode='r'); return np.asarray(a if box is None else a[box[1]:box[3],box[0]:box[2]]).astype('f4')/65535
