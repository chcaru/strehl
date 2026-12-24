"""Peeled layers to pictures: one curve for all, the ground's own light taken off, camera colour to sRGB."""
import numpy as np, cv2
from scipy.interpolate import PchipInterpolator
G='G:/strehl-work/tb4-wild-peel/'; Mx=np.load(G+'out/colour.npy')*14848; GR=np.load('G:/strehl-work/tb4-trial-dragonfly/G4.npy',mmap_mode='r')
O=(1536,1576); Y_=np.array([.2126,.7152,.0722],np.float32); g=lambda x,s:cv2.GaussianBlur(x,(0,0),s,borderType=cv2.BORDER_REFLECT)
c=PchipInterpolator([3,4.4,5.4,6.6,8,9.6,11.2,13,16],[0,3,10,25,46,68,84,94,99]); CURVE=lambda v:c(np.clip(v,3,16)).astype(np.float32)
def ground(y0,x0,H,W):
    y=np.arange(y0+O[1],y0+O[1]+H,dtype=np.float32)/4; x=np.arange(x0+O[0],x0+O[0]+W,dtype=np.float32)/4
    X,Yy=np.meshgrid(x,y); return cv2.remap(np.asarray(GR,np.float32),X,Yy,cv2.INTER_LINEAR)
def rgb(a): return (a.reshape(-1,3)@Mx).reshape(a.shape).astype(np.float32)
def look(v,sat=1.25,local=.45,mask=None,dark=14):
    """v: linear sRGB in DN, ground off -> 8-bit"""
    n=np.maximum(.5*(v@Y_)+.5*v.max(-1),0); l=np.log2(n+8); B=g(cv2.medianBlur(l.astype(np.float32),5),24); o=B-local*np.maximum(B-8.4,0)+1.1*(l-B); L=CURVE(o)
    u=v/np.maximum(n,.5)[...,None]; own=(n/(n+dark))[...,None]; r=g(v,1.6); rn=np.maximum(.5*(r@Y_)+.5*r.max(-1),.5)[...,None]; u=u*own+r/rn*(1-own)
    u=u/np.maximum(u@Y_,.1)[...,None]; u=1+(u-1)*sat; Y=np.where(L>8,((L+16)/116)**3,L/903.3)[...,None]; z=u*Y; y=np.clip(Y,1e-6,1); D=z-y
    with np.errstate(all='ignore'): t=np.where(D<0,y/-D,np.where(D>0,(1-y)/D,np.inf)).min(-1,keepdims=True)
    q=1/np.maximum(t,1e-6); s=np.where(q<.75,q,.75+.25*(1-np.exp(-(q-.75)/.25)))/np.maximum(q,1e-6); z=np.clip(y+D*s,0,1)
    if mask is not None: z=z*mask[...,None]
    return (np.where(z<=.0031308,z*12.92,1.055*np.maximum(z,1e-9)**(1/2.4)-.055)*255+.5).astype(np.uint8)
def save(p,a,q=93): cv2.imwrite(p,a[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,q] if p.endswith('jpg') else [])
