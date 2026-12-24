import numpy as np,cv2
cv2.setNumThreads(4)
g=lambda a,s:cv2.GaussianBlur(a,(0,0),s)
D=cv2.resize(np.load('depth4.npy'),(3168,4752),interpolation=cv2.INTER_CUBIC); D=g(D,3)
A=cv2.resize(np.array(np.load('G:/strehl-work/agent-develop-cyphogastra/m/floor/alpha.npy',mmap_mode='r')),(3168,4752),interpolation=cv2.INTER_AREA).astype('f4')/255
V=np.load('c-2.npy')
gy,gx=np.gradient(D); G=np.maximum(g(np.hypot(gx,gy),2),1/90)      # planes a pixel
n=g(V.max(2),4)/np.maximum(g(A,4),.2)                              # how much light the place has
c=np.clip(np.maximum(.95*np.sqrt(n),n),.10,.74)                    # share of the pitch that the line may fill
f=D-np.round(D)                                                    # 0 on a line; a line is one focus plane
half=c/2/G                                                         # px
half=np.clip(half,.55,8+6*cv2.resize(np.clip((np.load('body.npy')),0,1),(3168,4752)))  # a line is at most 16 px wide on the legs, 28 on the body
cov=np.clip(half-np.abs(f)/G+.5,0,1)
C=np.minimum(V/c[...,None],1.0)
E=C*cov[...,None]*A[...,None]
np.save('eng-lin.npy',E.astype('f2'))
np.save('eng-parts.npz.npy',np.stack([D,c,G],-1).astype('f4'))
enc=lambda v:np.where(v<=.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)
def out(v,name,q=93): cv2.imwrite(name,(np.clip(enc(v),0,1)[...,::-1]*255+.5).astype('u1'),[1,q,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
s=cv2.resize(E[440:4400],None,fx=2400/3960,fy=2400/3960,interpolation=cv2.INTER_AREA); out(s,'eng-2400.jpg')
out(E[1500:2300,1100:2100],'eng-crop.jpg')
print(s.shape, 'mean light kept', (g(E,40)[A>.99].sum()/g(V,40)[A>.99].sum()))
