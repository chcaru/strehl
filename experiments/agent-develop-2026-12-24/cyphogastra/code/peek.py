"""python peek.py out.png EV SIZE ZOOM x,y+x,y [arm,arm]: linear masters side by side at one lift; a row a place. SIZE px cut, ZOOM up (neg: down)."""
import sys, cv2, numpy as np
from see import enc
R='G:/strehl-work/agent-develop-cyphogastra/'
out,ev,n,z=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); arms=(sys.argv[6] if len(sys.argv)>6 else 'installed,ring-hits,ring-floor-hits').split(',')
M=[np.load(R+('m/floor/up.npy' if a=='floor' else 'src/%s/up.npy'%a),mmap_mode='r') for a in arms]; rows=[]
for p in sys.argv[5].split('+'):
    x,y=map(int,p.split(',')); x0=min(max(x-n//2,0),6336-n); y0=min(max(y-n//2,0),9504-n); r=[]
    for m,a in zip(M,arms):
        v=np.maximum(np.asarray(m[y0:y0+n,x0:x0+n]),0)*2**ev
        if z<0: v=cv2.resize(v,None,fx=-1/z,fy=-1/z,interpolation=cv2.INTER_AREA)
        k=v.max(-1,keepdims=True); v=enc(v*(1-np.exp(-k))/np.maximum(k,1e-9))
        if z>1: v=v.repeat(z,0).repeat(z,1)
        v=(v[...,::-1]*255+.5).astype(np.uint8).copy(); cv2.putText(v,'%s %d,%d'%(a,x,y),(4,14),0,.45,(255,255,255),1); r.append(np.pad(v,((0,4),(0,4),(0,0)),constant_values=90))
    rows.append(np.hstack(r))
cv2.imwrite(out,np.vstack(rows),[1,92])
