"""How far apart the planes are: the disc each point grows into, plane by plane away from its own.
A surface sharp in one plane, blurred by a disc of light, against the same surface as another plane saw it."""
import cv2, numpy as np
from scipy.ndimage import maximum_filter, gaussian_filter
from scipy.optimize import minimize_scalar, minimize
G='G:/strehl-work/tb3-plate-and-motion/'
P=np.load(G+'gwreel.npy',mmap_mode='r'); r=np.load(G+'relief.npz'); FILM=9900/1350
UM=3.87*FILM; M=.955; NW=5.6*(1+M/2.03); NOBJ=NW/M
H,W=P.shape[1:3]
zs=np.nan_to_num(r['zs']); m=r['m'].astype(np.uint8)
F=np.array([[FILM/8,0,(3680-FILM*W/2)/8],[0,FILM/8,(5470-FILM*H/2)/8]])
z=cv2.warpAffine(zs.astype('f4'),F,(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
def disc(D,sig,n=33,o=8):
    a=(np.arange(n*o)-(n*o-1)/2)/o; y,x=np.meshgrid(a,a); d=(np.hypot(x,y)<=D/2).astype(float); d=gaussian_filter(d,sig*o); d=d.reshape(n,o,n,o).mean((1,3)); return d/d.sum()
def kernel(D):
    n=int(np.ceil(D/2))*2+3; o=16
    a=(np.arange(n*o)-(n*o-1)/2)/o; y,x=np.meshgrid(a,a); d=(np.hypot(x,y)<=D/2).astype('f4').reshape(n,o,n,o).mean((1,3)); return d/d.sum()
rows=[]
for z0 in (50,90,110,120,130,140,150,158):
    where=cv2.erode((m[:0].size==0)*np.uint8(abs(z-z0)<3.5),np.ones((3,3)))>0
    if where.sum()<800: print(z0,'too few places'); continue
    sharp=np.array(P[z0-1:z0+2],'f4').mean(0)[...,1]*16
    for dz in (-120,-90,-60,-40,40,60,90):
        i=z0+dz
        if not 0<=i<199: continue
        q=np.array(P[i],'f4')[...,1]*16
        def cost(D):
            v=cv2.filter2D(sharp,-1,kernel(D),borderType=cv2.BORDER_REPLICATE)
            hp=lambda u: cv2.GaussianBlur(u,(0,0),1.)-cv2.GaussianBlur(u,(0,0),9.)
            A=hp(v)[where]; B=hp(q)[where]; g=(A@B)/(A@A); return ((B-g*A)**2).sum()/(B@B)
        c=[cost(D) for D in np.arange(1,22,.5)]; D0=1+.5*np.argmin(c); D=min(np.arange(D0-.4,D0+.41,.1),key=cost)
        rows.append((z0,dz,D,D*UM*NOBJ/abs(dz),min(c))); print(z0,'%+d'%dz,'disc film px %.1f'%D,'unexplained %.2f'%min(c),'um a plane %.1f'%rows[-1][3],int(where.sum()),flush=True)
g=np.array([r[3] for r in rows if r[4]<.35]); print('fits kept',len(g),'median um a plane %.1f'%np.median(g),'quartiles',np.percentile(g,[25,75]),'N on the object side %.2f'%NOBJ)
