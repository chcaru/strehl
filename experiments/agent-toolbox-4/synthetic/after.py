from lay import *
from scipy.optimize import minimize
o=(np.asarray(pic()).astype(np.float32)/65535.)**G; c=np.load('completed-linear.npy'); p=np.load('posed-linear.npy')
def sm(b): return cv2.resize(b.astype('f4'),None,fx=.125,fy=.125,interpolation=cv2.INTER_AREA)
def iou(b,ax):
    H,W=b.shape; a0=np.array([ax[0],2796.])/8; a1=np.array([ax[1],7396.])/8; u=(a1-a0)/np.linalg.norm(a1-a0)
    R=2*np.outer(u,u)-np.eye(2); t=a0-R@a0
    m=cv2.warpAffine(b,np.hstack([R,t[:,None]]),(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP); return np.minimum(b,m).sum()/np.maximum(b,m).sum()
B={k:sm(body(v)) for k,v in dict(captured=o,completed=c,posed=p).items()}
for k,b in B.items():
    r=max((minimize(lambda a:-iou(b,a),s,method='Nelder-Mead',options=dict(initial_simplex=np.array([s,np.add(s,[60,0]),np.add(s,[0,60])]))) for s in ([3150,3105],[3100,3080])),key=lambda r:-r.fun)
    print(k,'by the seam %.3f, by the best line %.3f at'%(iou(b,(3150,3105)),-r.fun),r.x.round())
def cr(l,x,y,w=560,h=560): return l[y:y+h,x:x+w]
save('v-pose1.png',np.vstack([np.hstack([cr(o,500,4250),cr(p,400,4250),cr(o,5000,4300),cr(p,5000,4400)]),np.hstack([cr(o,700,6650),cr(p,550,6600),cr(o,5000,6450),cr(p,4850,6550)])]))
save('v-pose2.png',np.vstack([np.hstack([cr(c,1500,1850),cr(p,1500,1850),cr(c,4180,1700),cr(p,4180,1700)]),np.hstack([cr(o,850,3750),cr(p,850,3750),cr(o,4300,4450),cr(p,4300,4450)])]))
