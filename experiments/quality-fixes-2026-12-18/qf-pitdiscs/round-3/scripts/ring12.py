"""Line 5 with the ground bound at 12 DN (the reviewer's u1.py, its numbers): change in rings from the ground's edge, the worst colour; and by colour within 64 px. python ring12.py <name> ... """
import sys, numpy as np, cv2, replay as r
from scipy import ndimage as nd
A=np.load(r.G/'out/my-rule.npy')
def ground():
    f=cv2.GaussianBlur(A[...,1].copy(),(0,0),6,borderType=cv2.BORDER_REPLICATE); lab,n=nd.label(f<12)
    if not n: return np.zeros(f.shape,bool),np.zeros(f.shape)
    sz=nd.sum(f<12,lab,range(1,n+1)); g=lab==1+int(np.argmax(sz)); d=nd.distance_transform_edt(g); inn=np.zeros_like(g); e=684 if r.W=='dragonfly' else 32; inn[e:-e,e:-e]=True; return g&inn,d
R=((0,8),(8,16),(16,32),(32,64),(64,128),(128,9999))
def rings(v,g,d): return [(v[x].astype(float)-A[x]).mean(0) if x.any() else np.zeros(3) for a,b in R for x in [g&(d>a)&(d<=b)]]
if __name__=='__main__':
    g,d=ground(); print(r.W,'ground under 12 DN: %d px'%g.sum())
    for n in sys.argv[1:]:
        q=rings(np.load(r.G/f'out/{n}.npy'),g,d); w=[float(max(x,key=abs)) for x in q]; print('  %-8s worst colour by ring'%n,np.round(w,3),'worst %.3f %s'%(max(map(abs,w)),'PASS' if max(map(abs,w))<=.1 else 'FAIL'),'| red',np.round([x[0] for x in q[:4]],2),'green',np.round([x[1] for x in q[:4]],2),'blue',np.round([x[2] for x in q[:4]],2))
