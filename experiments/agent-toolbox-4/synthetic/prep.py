import tifffile,numpy as np
a=tifffile.imread(r'G:/strehl-work/finals-2026-12-24/cyphogastra-c-finished.tiff')
np.save('c.npy',a)
def s(n,x0,y0,x1,y1):
    import cv2; cv2.imwrite(n,(a[y0:y1,x0:x1,::-1]>>8).astype('u1'))
s('v-rf.png',4500,800,5800,1500); s('v-lf.png',450,950,1500,1650)
