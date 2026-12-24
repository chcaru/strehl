"""Plants 24 faults of eight kinds in a copy of a finished picture. The key goes to a file that the hunter does
not open before the hunt is over. The seed comes from the system and is in the key too."""
import numpy as np,cv2,json,secrets
a=np.load('cy.npy').astype(np.float32)/65535; H,W=a.shape[:2]
seed=secrets.randbits(32); r=np.random.default_rng(seed)
lum=a.max(2); small=cv2.resize(lum,(W//8,H//8),interpolation=cv2.INTER_AREA)
animal=cv2.morphologyEx((small>.02).astype('uint8'),cv2.MORPH_CLOSE,np.ones((9,9),'uint8'))
inner=cv2.erode(animal,np.ones((9,9),'uint8'))
near=cv2.dilate(animal,np.ones((61,61),'uint8'))-cv2.dilate(animal,np.ones((13,13),'uint8'))
key=[];taken=[]
def place(m):
    ys,xs=np.nonzero(m)
    while 1:
        i=r.integers(len(ys)); y,x=int(ys[i]*8+4),int(xs[i]*8+4)
        if 150<x<W-150 and 150<y<H-150 and all(np.hypot(x-u,y-v)>260 for u,v in taken):
            taken.append((x,y)); return x,y
def disc(R,soft,ax=1.,rot=0.):
    n=int(R*1.6+soft*3); yy,xx=np.mgrid[-n:n+1,-n:n+1].astype(np.float32)
    u=xx*np.cos(rot)+yy*np.sin(rot); v=-xx*np.sin(rot)+yy*np.cos(rot)
    d=np.hypot(u,v*ax)/1.; return n,np.clip((R-d)/max(soft,1)+.5,0,1)[...,None]
kinds=['flat patch','false hue','repeated repair','step in light','crumb','fibre','coloured dot','speck on ground']
for k in kinds:
    for lev in ('weak','middle','strong'):
        s={'weak':0,'middle':1,'strong':2}[lev]
        x,y=place(near if k=='speck on ground' else inner); size=0
        if k in('flat patch','false hue','step in light'):
            R=[22,36,55][s]; size=R; n,m=disc(R,4 if k!='step in light' else 1,r.uniform(1,1.6),r.uniform(0,3.1))
            c=a[y-n:y+n+1,x-n:x+n+1]
            if k=='flat patch': new=cv2.GaussianBlur(c,(0,0),R/4)
            elif k=='false hue':
                g=c.mean(2,keepdims=True); t=[.35,.55,.8][s]; ch=r.integers(3)
                new=c*(1-t)+t*g*np.where(np.arange(3)==ch,1.5,.75)
            else: new=c*[1.12,1.22,1.4][s]
            a[y-n:y+n+1,x-n:x+n+1]=np.clip(c*(1-m)+new*m,0,1)
        elif k=='repeated repair':
            R=[26,38,55][s]; size=R; n,m=disc(R,5); th=r.uniform(0,6.28); D=R*2.3
            u,v=int(x+D*np.cos(th)),int(y+D*np.sin(th))
            src=a[v-n:v+n+1,u-n:u+n+1].copy(); c=a[y-n:y+n+1,x-n:x+n+1]; a[y-n:y+n+1,x-n:x+n+1]=c*(1-m)+src*m
        elif k in('crumb','speck on ground'):
            R=[4,7,12][s] if k=='crumb' else [2,4,7][s]; size=R; n=R*3
            nz=cv2.GaussianBlur(r.normal(size=(2*n+1,2*n+1)).astype(np.float32),(0,0),R/2.2); nz/=nz.std()
            yy,xx=np.mgrid[-n:n+1,-n:n+1]; m=np.clip((1-np.hypot(xx,yy)/R+.35*nz)*R/2,0,1).astype(np.float32)[...,None]
            col=np.array([.62,.56,.46],np.float32)*[.6,.8,1][s]*(1 if k=='crumb' else [.25,.5,.9][s])
            new=col*(1+.18*nz[...,None]); c=a[y-n:y+n+1,x-n:x+n+1]; a[y-n:y+n+1,x-n:x+n+1]=np.clip(c*(1-m)+new*m,0,1)
        elif k=='fibre':
            L=[90,130,190][s]; size=L; w=[1.6,2.2,3][s]; t=np.linspace(-1,1,60); th=r.uniform(0,3.14); b=r.uniform(-.35,.35)
            px=t*L/2; py=b*L*(t**2-.4); X=x+px*np.cos(th)-py*np.sin(th); Y=y+px*np.sin(th)+py*np.cos(th)
            m=np.zeros((H,W),np.float32) if 0 else np.zeros((400,400),np.float32)
            pts=np.stack([X-x+200,Y-y+200],1); big=np.zeros((1600,1600),'uint8')
            cv2.polylines(big,[np.round(pts*4).astype(int)],False,255,max(1,round(w*4)),cv2.LINE_AA)
            m=cv2.resize(big,(400,400),interpolation=cv2.INTER_AREA).astype(np.float32)/255*[.4,.6,.85][s]
            y0,x0=max(0,y-200),max(0,x-200); y1,x1=min(H,y+200),min(W,x+200)
            mm=m[y0-y+200:y1-y+200,x0-x+200:x1-x+200,None]; c=a[y0:y1,x0:x1]
            a[y0:y1,x0:x1]=c*(1-mm)+mm*np.array([.75,.74,.7],np.float32)
        else:
            R=[1.2,1.8,2.6][s]; size=R; n=8; yy,xx=np.mgrid[-n:n+1,-n:n+1]; m=np.clip(R-np.hypot(xx,yy)+.5,0,1)[...,None].astype(np.float32)
            col=np.array([[1,.1,.1],[.1,1,.15],[.25,.2,1]],np.float32)[r.integers(3)]
            c=a[y-n:y+n+1,x-n:x+n+1]; a[y-n:y+n+1,x-n:x+n+1]=c*(1-m)+col*m
        key.append(dict(kind=k,level=lev,x=x,y=y,size=float(size)))
json.dump(dict(seed=seed,faults=key),open('hunt/KEY-do-not-open.json','w'),indent=1)
np.save('hunt/planted.npy',(a*65535).round().astype('uint16'))
print('planted',len(key))
