import tifffile,cv2,numpy as np
b='G:/strehl-work/finals-2026-12-24/'
for n,o in (('cyphogastra-c-finished.tiff','cy'),('sternocera-b-deep.tiff','st'),('green-scarab-a2.tif','sc')):
    a=tifffile.imread(b+n); print(n,a.shape,a.dtype,a.max())
    np.save(f'{o}.npy',a[...,:3])
    s=(a[...,:3]/(65535 if a.dtype==np.uint16 else 255)*255).round().astype('uint8')
    h=1600; w=round(s.shape[1]*h/s.shape[0])
    cv2.imwrite(f'{o}-small.jpg',cv2.resize(s,(w,h),interpolation=cv2.INTER_AREA)[...,::-1],[1,92])
