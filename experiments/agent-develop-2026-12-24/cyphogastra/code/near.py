"""python near.py out.png x,y,w,h,ZOOM name=file ... : one place, any files, whole-master pixels"""
import sys,cv2,numpy as np
from see import load
x,y,w,h,z=map(int,sys.argv[2].split(',')); r=[]
for a in sys.argv[3:]:
    n,f=a.split('='); q=np.asarray(load(f)[y:y+h,x:x+w]); q=(q/257+.5).astype(np.uint8) if q.dtype==np.uint16 else q; q=q[...,::-1].repeat(z,0).repeat(z,1); q=np.pad(q,((18,0),(0,6),(0,0)),constant_values=60).copy(); cv2.putText(q,n,(4,13),0,.42,(255,255,255),1); r.append(q)
cv2.imwrite(sys.argv[1],np.hstack(r))
