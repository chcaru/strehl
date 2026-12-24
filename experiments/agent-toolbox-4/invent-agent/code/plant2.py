"""Second hunt, only for the kinds that the first one missed: 6 steps in light, 3 false hues, 3 repeated repairs, all of the weak
or middle strength. Each place is shown twice: as it is, and flattened (light and hue less their surroundings)."""
import numpy as np,cv2,json,secrets
a=np.load('cy.npy').astype(np.float32)/65535; H,W=a.shape[:2]; seed=secrets.randbits(32); r=np.random.default_rng(seed)
lum=a.max(2); small=cv2.resize(lum,(W//8,H//8),interpolation=cv2.INTER_AREA); m0=cv2.erode(cv2.morphologyEx((small>.02).astype('uint8'),cv2.MORPH_CLOSE,np.ones((9,9),'uint8')),np.ones((9,9),'uint8'))
box=(2000,1400,4200,7200); ys,xs=np.nonzero(m0); T=[];K=[]
def disc(R,soft,ax,rot):
    n=int(R*1.8+soft*3); yy,xx=np.mgrid[-n:n+1,-n:n+1].astype(np.float32); u=xx*np.cos(rot)+yy*np.sin(rot); v=-xx*np.sin(rot)+yy*np.cos(rot)
    return n,np.clip((R-np.hypot(u,v*ax))/max(soft,1)+.5,0,1)[...,None]
for k,s in [('step in light',0)]*3+[('step in light',1)]*3+[('false hue',0)]*3+[('repeated repair',0)]*2+[('repeated repair',1)]:
    while 1:
        i=r.integers(len(ys)); x,y=int(xs[i]*8+4),int(ys[i]*8+4)
        if box[0]<x<box[2] and box[1]<y<box[3] and all(np.hypot(x-u,y-v)>260 for u,v in T): break
    T.append((x,y)); R={'step in light':[22,36],'false hue':[22,36],'repeated repair':[26,38]}[k][s]
    n,m=disc(R,1 if k=='step in light' else 4,r.uniform(1,1.6),r.uniform(0,3.1)); c=a[y-n:y+n+1,x-n:x+n+1].copy()
    if k=='step in light': new=c*[1.12,1.22][s]
    elif k=='false hue': g=c.mean(2,keepdims=True); ch=r.integers(3); new=c*.65+.35*g*np.where(np.arange(3)==ch,1.5,.75)
    else: th=r.uniform(0,6.28); u,v=int(x+R*2.3*np.cos(th)),int(y+R*2.3*np.sin(th)); new=a[v-n:v+n+1,u-n:u+n+1].copy()
    a[y-n:y+n+1,x-n:x+n+1]=np.clip(c*(1-m)+new*m,0,1); K.append(dict(kind=k,level=['weak','middle'][s],x=x,y=y,size=R))
json.dump(dict(seed=seed,faults=K),open('hunt/KEY2-do-not-open.json','w'))
g=cv2.GaussianBlur(np.log2(a+.012),(0,0),3.2); base=cv2.GaussianBlur(g,(0,0),38); d=g-base
L=d.mean(2); sd=np.sqrt(cv2.GaussianBlur(L*L,(0,0),60)); F=np.clip(.5+.16*L/(sd+.06),0,1)
C=d-L[...,None]; F=np.clip(F[...,None]+C*.55,0,1); F[cv2.GaussianBlur(a.max(2),(0,0),4)<.012]=0
def tile(z,name,x,y,w,h,s):
    c=(np.clip(z[y:y+h,x:x+w],0,1)*255).astype('uint8'); c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
    for X in range((x//200+1)*200,x+w,200): cv2.putText(c,str(X),(int((X-x)*s)-14,12),0,.4,(255,255,255),1); cv2.line(c,(int((X-x)*s),14),(int((X-x)*s),20),(255,255,255),1)
    for Y in range((y//200+1)*200,y+h,200): cv2.putText(c,str(Y),(2,int((Y-y)*s)+4),0,.4,(255,255,255),1)
    cv2.imwrite(f'hunt/{name}.jpg',c[...,::-1],[1,93])
i=0
for y in(1400,2850,4300,5750):
    tile(F,f'f-{i}',1900,y,2400,1500,.66); i+=1
