"""Two versions of the butterfly's master. python grade.py calm|velvet out.tiff   ; or grade.py NAME out.png x,y[,x,y..] for places."""
import sys,numpy as np,cv2,tifffile
from scipy.optimize import brentq
cv2.setNumThreads(4); W=np.array([.2126,.7152,.0722],np.float32)
m=np.rot90(tifffile.memmap('src/master.tiff',mode='r')); H,Wd=m.shape[:2]
SET=dict(calm=dict(ev=1.9,shade=0.,velvet=.45,calm=0.,punch=1.05,sat=1.0,top=6.,form=0.,each=.7),
         velvet=dict(ev=.55,shade=0.,velvet=1.1,calm=0.,punch=1.3,sat=1.14,top=6.,form=1.,each=.12))
def box(a,r): return cv2.boxFilter(a,-1,(2*r+1,2*r+1),borderType=cv2.BORDER_REFLECT)
def quarter():
    try: return np.load('q4.npy')
    except OSError:
        q=np.concatenate([np.asarray(m[y:y+32]).reshape(8,4,Wd//4,4,3).mean((1,3)) for y in range(0,H,32)]); np.save('q4.npy',q); return q
q=quarter(); l=np.log2(np.maximum(q@W,1e-4)).astype(np.float32)
def guided(l,r,e):
    mu=box(l,r); v=box(l*l,r)-mu*mu; a=v/(v+e); b=mu-a*mu; return box(a,r)*l+box(b,r)
B=guided(l,24,.5)                                         # broad light, in stops, edges kept
env=cv2.GaussianBlur(cv2.dilate(q.max(2),np.ones((3,3))),(0,0),2)   # is anything of the animal near?
smooth=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def shoulder(a,top): return brentq(lambda s:(1-a)/(s*np.log1p((top-a)/s))-1,1e-3,50)
GAP=np.array([(0,9504),(0,9150),(70,9010),(150,8960),(240,8975),(330,9065),(400,9215),(430,9380),(440,9504)],np.float32)
def maps(p):
    b=B+p['ev']; g=np.zeros_like(b)
    g-=p['calm']*np.maximum(b-(-1.6),0)                   # broad bright places come down, their sparkle stays
    d=np.maximum(-3.0-b,0); g+=p['shade']*np.minimum(d,3)-p['velvet']*np.minimum(np.maximum(-2.6-b,0),2.)*.5
    if p['form']:                                         # hand set: the light leads from the shoulder down the fan to the rose field
        yy,xx=np.mgrid[0:H//4,0:Wd//4].astype(np.float32)*4
        def spot(x,y,rx,ry): return np.exp(-(((xx-x)/rx)**2+((yy-y)/ry)**2))
        g+=p['form']*(.45*spot(3000,6600,1500,2300)+.30*spot(2900,3000,1300,1500)+.45*spot(4800,6400,650,1500)-.8*spot(100,900,1700,1700)-.6*spot(100,7600,1100,2700)-.4*spot(4750,1000,800,650)-.35*spot(5500,2000,700,1200))
    if p['form']:                                         # the blurred thing in the gap of the tail: to black, inside a traced line. CUT, and counted
        k=np.zeros(b.shape,np.uint8); cv2.fillPoly(k,[np.round(GAP/4).astype(np.int32)],1); k&=(q.max(2)<.09).astype(np.uint8)
        k=cv2.morphologyEx(k,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); maps.cut=float(k.mean()); g-=14*cv2.GaussianBlur(k.astype(np.float32),(0,0),2.5)
    return p['ev']+g
def run(p,G,y0,y1,x0=0,x1=Wd):
    a=np.asarray(m[y0:y1,x0:x1]).copy()
    up=lambda f:cv2.remap(f,((np.arange(x0,x1,dtype=np.float32)-1.5)/4)[None].repeat(y1-y0,0),((np.arange(y0,y1,dtype=np.float32)-1.5)/4)[:,None].repeat(x1-x0,1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    a=np.maximum(a-.0009*np.array([.8,1,1.05],np.float32),-10); a*=smooth(up(env),.0014,.006)[...,None]
    L=np.maximum(a@W,0)
    L=np.maximum(L,.12*np.maximum(a.max(2),0)); mn=a.min(2); t=np.where(mn<0,L/np.maximum(L-mn,1e-9),1)     # some violet has NEGATIVE luminance: give it a little light, or it turns to black holes
    a=L[...,None]+(a-L[...,None])*t[...,None]*p['sat']   # into the gamut, hue and light kept
    a=np.maximum(a,0)
    b=up(B); dl=np.log2(np.maximum(L,1e-5))-b; g=up(G)+(p['punch']-1)*np.clip(dl,-2,2)*smooth(L,.002,.01)
    a*=np.exp2(g)[...,None]
    M=a.max(2); A=.55; s=run.s
    y=np.where(M<A,M,A+(1-A)*np.log1p(np.maximum(M-A,0)/s)/np.log1p((p['top']-A)/s))
    f=lambda v:np.where(v<A,v,A+(1-A)*np.log1p(np.maximum(v-A,0)/s)/np.log1p((p['top']-A)/s))
    c=np.minimum(f(a),1); a*=(y/np.maximum(M,1e-9))[...,None]; a+=(c-a)*p['each']        # each colour by itself: scales shine; together: hue holds
    pale=.35*smooth(M,1.5,10)[...,None]; a=a+(y[...,None]-a)*pale               # only the hottest scales pale a little
    return np.clip(a,0,1)
enc=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.maximum(x,1e-9)**(1/2.4)-.055)
if __name__=='__main__':
    p=SET[sys.argv[1]]; run.s=shoulder(.55,p['top']); G=maps(p).astype(np.float32); out=sys.argv[2]
    if len(sys.argv)>3:
        o=[]
        for c in sys.argv[3:]:
            x,y=map(int,c.split(',')); o.append(np.pad(enc(run(p,G,y-250,y+250,x-250,x+250)),((0,4),(0,4),(0,0)),constant_values=.4))
        while len(o)%3: o.append(o[0]*0)
        cv2.imwrite(out,(np.vstack([np.hstack(o[i:i+3]) for i in range(0,len(o),3)])[...,::-1]*255+.5).astype(np.uint8))
    else:
        o=tifffile.memmap(out,shape=(H,Wd,3),dtype=np.uint16,photometric='rgb'); 
        for y in range(0,H,512): o[y:y+512]=(enc(run(p,G,y,min(y+512,H)))*65535+.5).astype(np.uint16)
        o.flush()
