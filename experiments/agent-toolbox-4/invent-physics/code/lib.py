import numpy as np, cv2
cv2.setNumThreads(4)
W='G:/strehl-work/tb4-invent-physics/'; M=W+'m/'
G0=np.array([.00021,.00023,.00039],np.float32); GX=np.array([.0002,.00026,.00051],np.float32)     # the ground of each master, median
K=np.array([1/2.93,1/2.83,1/2.45],np.float32)        # harsh light on a matte place, over crossed light there: see k.py
def lights(y0,y1,x0,x1):
    H=np.load(M+'H.npy',mmap_mode='r')[y0:y1,x0:x1]-G0; X=np.load(M+'X.npy',mmap_mode='r')[y0:y1,x0:x1]-GX
    return H,X*K
def share(H,B,s=1.):
    """matte share of the light: 1 where the crossed capture explains the harsh one, 0 on a mirror"""
    g=lambda a:cv2.GaussianBlur(a.sum(-1),(0,0),s); return g(B)/np.maximum(g(H),3e-4)
def tone(a,g=10.,p=1.):
    a=np.maximum(a*g,0); L=a.max(-1,keepdims=True); a=a/(1+L); return np.clip(a,0,1)**(1/2.2)
def u8(a): return (255*np.clip(a,0,1)+.5).astype(np.uint8)
def save(n,a,q=93): cv2.imwrite(n,u8(a)[...,::-1],[1,q])
