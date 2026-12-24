"""the control: the same subtraction with the crossed capture moved aside must not put the crumbs out."""
from lib import *
from scipy.ndimage import binary_erosion
d=np.load(M+'fd.npy',mmap_mode='r'); y0,y1,x0,x1=1900,7900,2100,4300; H,B=lights(y0,y1,x0,x1); D=np.asarray(d[y0:y1,x0:x1])>.9; near=(cv2.dilate(D.astype(np.uint8),np.ones((25,25),np.uint8))>0)&~(cv2.dilate(D.astype(np.uint8),np.ones((9,9),np.uint8))>0)
for s in (0,2,6,24):
    b=np.roll(B,s,1); S=np.maximum(H-b,0).sum(-1); print('crossed moved %2d px: light on the crumbs over skin beside: harsh %.2f, after subtraction %.2f'%(s,np.median(H.sum(-1)[D])/np.median(H.sum(-1)[near]),np.median(S[D])/np.median(S[near])))
