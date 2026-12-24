from lay import *
def lab_(l,t):
    im=(shown(l)*255+.5).astype('u1').copy(); cv2.rectangle(im,(0,0),(9*len(t)+12,24),(24,24,24),-1); cv2.putText(im,t,(6,17),cv2.FONT_HERSHEY_SIMPLEX,.5,(215,215,215),1,cv2.LINE_AA); return im
def out(n,im,q=90): cv2.imwrite('pictures/'+n,im[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,q]); print(n,im.shape)
f=np.load('front.npz'); c=lambda v:v[60:560,120:1250]
out('front-claw-trial.jpg',np.vstack([np.hstack([lab_(c(f['T']),'captured: right front foot'),lab_(c(f['stump']),'drawn from its twin: a torn stump')]),np.hstack([lab_(c(f['rm']),'drawn from the right middle foot, seven joints'),lab_(c(f['lm']),'drawn from the left middle foot, mirrored')])]))
m=np.load('mid.npz'); c=lambda v:v[130:1100,180:1200]
out('middle-foot-trial.jpg',np.vstack([np.hstack([lab_(c(m['T']),'captured: right middle foot'),lab_(c(m['joints+claw']),'drawn from the left one, mirrored, seven joints')]),np.hstack([lab_(c(m['stump']),'the same, only what a stump would tell'),lab_(c(m['two_points']),'the same, the end of the foot put right by one point')])]),85)
z=np.load('left-front.npz'); c=lambda v:v[330:,60:]
out('torn-foot-completed.jpg',np.hstack([lab_(c(z['T']),'captured: left front foot, torn'),lab_(c(z['v']),'completed from the right one, mirrored')]))
o=(np.asarray(pic()).astype(np.float32)/65535.)**G; p=np.load('posed-linear.npy'); k=np.load('completed-linear.npy')
r=lambda l:cv2.resize(l,None,fx=.13,fy=.13,interpolation=cv2.INTER_AREA)
H,W=o.shape[:2]; X,Y=np.meshgrid(np.arange(0,W,4,dtype='f4'),np.arange(0,H,4,dtype='f4')); s=o[::4,::4]
a0=np.array([3150,2796.]);u=np.array([-45,4600.]);u/=np.linalg.norm(u); d=(X-a0[0])*u[1]-(Y-a0[1])*u[0]
w=(d>0); mx=X-2*d*w*u[1]; my=Y+2*d*w*u[0]
kal=cv2.remap(cv2.GaussianBlur(s,(0,0),.8),(mx/4).astype('f4'),(my/4).astype('f4'),cv2.INTER_LINEAR)
kal=cv2.resize(kal,(r(o).shape[1],r(o).shape[0]),interpolation=cv2.INTER_AREA)
amber=k; dr=np.load('posed-drawn.npy'); mo=np.load('posed-moved.npy'); g=lum(p)[...,None]**.6
mk=np.repeat(g*.6,3,-1).astype('f4'); mk[mo]=g[mo]*np.array([.25,.7,1.],'f4')*1.3+np.array([0,.03,.08],'f4'); mk[dr]=g[dr]*np.array([1.,.55,.05],'f4')*1.6+np.array([.12,.05,0],'f4')
out('whole.jpg',np.hstack([lab_(r(o),'C finished'),lab_(r(p),'torn foot completed, six legs in one pose'),lab_(r(mk),'moved: blue. drawn: amber'),lab_(kal,'false: the left half laid over the right')]),88)
