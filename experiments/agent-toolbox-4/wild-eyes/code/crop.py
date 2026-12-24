import numpy as np, tifffile, cv2
for n,m,(x,y) in (('scar','green-scarab',(3584,3916)),('stern','black-jewel-beetle',(3584,2910))):
    a=np.rot90(tifffile.imread(f'G:/strehl-work/qf-c27/masters/{m}/ring-floor-hits/master.tiff')); w=np.load(f'../m/{n}-whole.npy'); h,k=w.shape[:2]; c=np.ascontiguousarray(a[y:y+2*h,x:x+2*k]).astype(np.float32); np.save(f'../m/{n}-master.npy',c)
    q=cv2.resize(c,(k,h),interpolation=cv2.INTER_AREA); f=lambda v:np.log1p(np.maximum(v,0)/np.median(v)).astype(np.float32); print(n,c.shape,'shift against the window',cv2.phaseCorrelate(f(q[...,1]),f(w[...,1])),np.percentile(c,[1,50,90,99,99.9]).round(4),c.max(), 'ground',np.percentile(c[-300:,1300:1360],50))
