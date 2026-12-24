import tifffile,numpy as np
# the chosen finished picture, back in the master's upright frame, half size, linear light
a=tifffile.memmap('G:/strehl-work/finals-2026-12-24/cyphogastra-c-finished.tiff',mode='r')
x0,y0,x1,y1=100,604,6544,9016
o=np.zeros((4752,3168,3),'f4')
full=np.zeros((9504,6336,3),'u2')
full[y0:y1,x0:6336]=a[:, :6336-x0]
v=full.reshape(4752,2,3168,2,3)
for r in range(0,4752,216):
    b=v[r:r+216].astype('f4')/65535; b=np.where(b<=.04045,b/12.92,((b+.055)/1.055)**2.4); o[r:r+216]=b.mean((1,3))
np.save('c-2.npy',o)
print(o.max(),np.percentile(o[o.max(2)>0],[5,50,95]))
