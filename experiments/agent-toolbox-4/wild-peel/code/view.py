import numpy as np,cv2
G='G:/strehl-work/tb4-wild-peel/'
def tone(a,gain=1.0,floor=0.):
    a=np.maximum(np.asarray(a,np.float32)-floor,0)*gain; n=a.max(-1,keepdims=True); 
    t=np.log2(1+n/12)/np.log2(1+4000/12); return (np.clip(a/np.maximum(n,1e-3)*t**1.15,0,1)*255).astype(np.uint8)
def save(p,rgb): cv2.imwrite(p,rgb[...,::-1])
