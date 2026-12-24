"""python prep.py : both lights upright on one frame. H harsh, X crossed laid on H by the recorded affine fit (one cubic resampling, linear light).
Full size float32 .npy, and a mean of 4 x 4 for looking."""
import cv2, json, numpy as np, tifffile
cv2.setNumThreads(4); M='G:/strehl-work/qf-c27/masters/'; O='G:/strehl-work/tb4-invent-physics/m/'
f=np.array(json.load(open('C:/strehl-scratch/impl/wt/agent-develop-cyphogastra/experiments/agent-develop-2026-12-24/cyphogastra/crossed-shift.json'))['fit'])
A=np.array([[1+f[1,0]/1000,f[2,0]/1000,f[0,0]-3.168*f[1,0]-4.752*f[2,0]],[f[1,1]/1000,1+f[2,1]/1000,f[0,1]-3.168*f[1,1]-4.752*f[2,1]]])
for n,k in (('cyphogastra-night','H'),('cyphogastra-crossed','X')):
    a=np.ascontiguousarray(np.rot90(tifffile.imread(M+n+'/ring-floor-hits/master.tiff')))
    if k=='X': a=cv2.warpAffine(a,A,(a.shape[1],a.shape[0]),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP)
    np.save(O+k+'.npy',a); q=cv2.resize(a,(a.shape[1]//4,a.shape[0]//4),interpolation=cv2.INTER_AREA); np.save(O+k+'4.npy',q)
    print(k,a.shape,a.dtype,a.min(),a.max(),np.median(a[4000:6000,2500:3800],(0,1)))
    d=tifffile.TiffFile(M+n+'/ring-floor-hits/result.depth.tif'); D=np.stack([np.rot90(p.asarray()) for p in d.pages]); 
    if k=='X':
        B=A.copy(); B[:,2]=(A[:,:2]@[7.5,7.5]+A[:,2]-7.5)/16; D=np.stack([cv2.warpAffine(p.astype(np.float32),B,(p.shape[1],p.shape[0]),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP) for p in D])
    np.save(O+k+'d.npy',D.astype(np.float32)); print(D.shape,D[0].min(),D[0].max(),D[1].max())
