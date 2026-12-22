"""light against distance from the edge of the two white flakes and the wing case rim, with and without the groups"""
import numpy as np,tifffile,cv2,sys
W='C:/strehl-scratch/impl/qf-javanicafinish/runs/'; L=np.array([.2126,.7152,.0722],np.float32)
M=[(n,np.asarray(tifffile.memmap(W+n+'/master.tiff'))) for n in sys.argv[1:]]
for name,(x,y,s) in dict(flakes=(3100,4960,300)).items():
    b=M[0][1][y:y+s,x:x+s]@L; g=cv2.GaussianBlur(b,(0,0),1); core=(g>.25).astype(np.uint8)
    n,l,st,c=cv2.connectedComponentsWithStats(core); k=np.isin(l,[i for i in range(1,n) if st[i,4]>800]); print(name,'core px',k.sum())
    out=cv2.distanceTransform((~k).astype(np.uint8),cv2.DIST_L2,5); inn=cv2.distanceTransform(k.astype(np.uint8),cv2.DIST_L2,5); d=np.where(k,-inn,out)
    for nm,m in M:
        a=m[y:y+s,x:x+s]; v=a@L
        print(' %-16s'%nm,' '.join('%d:%.4f'%(t,np.median(v[(d>t-.5)&(d<=t+.5)])) for t in (-12,-8,-5,-3,-2,-1,1,2,3,4,5,6,7,8,10,12,16,20)))
