"""The whole render's own master against the window's arm 1 and kept planes, one place.   python -B master4.py <subject> <out> <half> <z> <ev> x,y plane ..."""
from lib4 import *
from bench import develop
import planes_of as po
n,out,half,z_,ev,at,*ps=sys.argv[1:]; half,z_,ev=int(half),int(z_),float(ev); x,y=map(int,at.split(',')); S=photograph(n); x0,y0,_,_=frame(n); k=half+10; box=(x-half,y-half,2*half,2*half); c=[]
def put(t,im): im=np.pad(im[...,::-1].repeat(z_,0).repeat(z_,1),((22,4),(0,6),(0,0))); cv2.putText(im,t,(2,15),0,.45,(255,255,255),1,16); c.append(im)
m=(np.asarray(develop(lambda p:p.light.copy(),{'exposure':lib3.OWN[n]+ev},like=S).crop(box))/257).round().astype('u1'); put('whole render',m)
a=np.ascontiguousarray(arm(n,'today')[y-y0-k:y-y0+k,x-x0-k:x-x0+k]); w=drawn(S,x-k,y-k,a,box,lib3.OWN[n]+ev); put('window, today',w); print('window against whole render: %.1f of 255 at the middle, most %d'%(np.abs(m.astype(int)-w).mean(),np.abs(m.astype(int)-w).max()))
for p in ps: g=po.plane(n,int(p))[y-y0-k:y-y0+k,x-x0-k:x-x0+k]; put('plane '+p,drawn(S,x-k,y-k,np.ascontiguousarray(g),box,lib3.OWN[n]+ev))
r=[np.hstack(c[i:i+4]) for i in range(0,len(c),4)]; W=max(v.shape[1] for v in r); cv2.imwrite(out,np.vstack([np.pad(v,((0,0),(0,W-v.shape[1]),(0,0))) for v in r]))
