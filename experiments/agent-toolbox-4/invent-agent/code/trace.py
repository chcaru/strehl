import numpy as np,cv2,tifffile
B='G:/strehl-work/qf-c27/masters/'
M=[('harsh, today','cyphogastra-night/installed'),('harsh, ring','cyphogastra-night/ring-hits'),('harsh, ring + haze','cyphogastra-night/ring-floor-hits'),('crossed, today','cyphogastra-crossed/installed'),('crossed, ring + haze','cyphogastra-crossed/ring-floor-hits')]
mm=[(n,tifffile.memmap(B+p+'/master.tiff',mode='r')) for n,p in M]
fin=np.load('cy.npy',mmap_mode='r'); H0,W0=mm[0][1].shape[:2]
def cut(m,x,y,r):
    x0,x1=x-r,x+r; s=np.asarray(m[max(x0,0):min(x1,H0), W0-y-r:W0-y+r],np.float32)[:,::-1].transpose(1,0,2)
    o=np.zeros((2*r,2*r,3),np.float32); a=max(0,-x0); o[:s.shape[0],a:a+s.shape[1]]=s; return o
def tone(B):
    g=np.percentile(B.max(2),97); B=np.clip(B/max(g,1e-4),0,None); return (np.clip(B,0,1)**(1/2.2)*255).astype('uint8')
places=[('a round black hole',5621,1155),('a small square',3485,3300),('a smooth strip',3060,5850),('an oval hole',4480,1815),('facets end',3640,830),('grey hem',1914,5274)]
R=70; rows=[]
for name,x,y in places:
    cs=[(fin[y-R:y+R,x-R:x+R]>>8).astype('uint8')]; ref=None
    for n,m in mm:
        X,Y=x+100,y+604
        if ref is None: big=cut(m,X,Y,R); ref=cut(m,X,Y,200).max(2)
        elif 'crossed' in n:
            w=cut(m,X,Y,260).max(2); f=lambda q:cv2.GaussianBlur(np.log(np.maximum(q,1e-4)),(0,0),1.5)-cv2.GaussianBlur(np.log(np.maximum(q,1e-4)),(0,0),12)
            c=cv2.matchTemplate(f(w).astype(np.float32),f(ref)[40:360,40:360].astype(np.float32),cv2.TM_CCOEFF_NORMED); _,v,_,(px,py)=cv2.minMaxLoc(c)
            dx,dy=px-100,py-100; print(name,n,'shift',dx,dy,'score',round(v,2)); big=cut(m,X+dx,Y+dy,R)
        else: big=cut(m,X,Y,R)
        cs.append(tone(big))
    cs=[cv2.resize(c,None,fx=2.2,fy=2.2,interpolation=cv2.INTER_CUBIC) for c in cs]
    row=np.hstack([np.hstack([c,np.zeros((c.shape[0],6,3),'uint8')]) for c in cs]); t=np.zeros((22,row.shape[1],3),'uint8')
    for i,n in enumerate(['finished']+[q[0] for q in M]): cv2.putText(t,(name+': ' if i==0 else '')+n,(4+i*(cs[0].shape[1]+6),16),0,.45,(255,255,255),1,cv2.LINE_AA)
    rows+=[t,row]
cv2.imwrite('hunt/trace.jpg',np.vstack(rows)[...,::-1],[1,93])
