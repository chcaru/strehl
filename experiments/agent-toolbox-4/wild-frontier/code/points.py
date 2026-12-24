import numpy as np,cv2,tifffile
from scipy import ndimage as nd
cv2.setNumThreads(4)
D=np.load('depth4.npy');M=np.load('mask4.npy');S=np.maximum(np.load('S4.npy'),0)
F='G:/strehl-work/agent-develop-cyphogastra/out/crossed-mix-mended-2.tiff'
im=tifffile.imread(F); print(im.shape,im.dtype)
sc=65535. if im.dtype==np.uint16 else 255.
C=np.zeros((2376,1584,3),'f4'); c=cv2.resize(im,(1611,2103),interpolation=cv2.INTER_AREA).astype('f4')/sc
# finished frame = upright master minus (100, 604)
C[151:151+2103,25:25+1559]=c[:2103,:1559] if 151+2103<=2376 else c[:2376-151,:1559]
np.save('C4.npy',C)
g=lambda a,s:cv2.GaussianBlur(a,(0,0),s)
lum=C@np.array([.25,.55,.2],'f4'); s=S@np.array([.3,.5,.2],'f4'); s=(s/np.percentile(s[M>.9],99.5)).clip(0,1)**.45
inside=M>.6
hx=cv2.magnitude(cv2.Sobel(g(M,1.5),5,1,0),cv2.Sobel(g(M,1.5),5,0,1)); rim=(hx/hx.max())
T=np.clip(.75*lum/np.percentile(lum[inside],99)+.45*s,0,1); 
local=lum+s; T2=np.clip((g(T,2)-.10)*1.15+np.clip((local-g(local,6))*1.6,-.2,.5)+.10*rim**.6,0.02,1)*inside
np.save('T4.npy',T2.astype('f4'))
mm=230/1880.
r=.66+3.4*(1-T2)**2.2           # mm between glints: close where the picture is bright
r=r/mm
score=(local-g(local,2.5))*3+T2+.25*rim; score=np.where(inside&(T2>.05),score,-9)
rng=np.random.default_rng(3); score=score+rng.normal(0,.04,score.shape)
ys,xs=np.unravel_index(np.argsort(-score,axis=None)[:int((score>-5).sum())],score.shape)
occ=np.zeros(score.shape,bool); out=[]
yy,xx=np.mgrid[-30:31,-30:31]; dd=np.hypot(yy,xx)
P=np.pad(occ,30)
for y,x in zip(ys,xs):
    if P[y+30,x+30]: continue
    out.append((y,x)); P[y:y+61,x:x+61]|=dd<r[y,x]
q=np.array(out); print('points',len(q))
near=np.percentile(D[M>.9],99.8);far=np.percentile(D[M>.9],.2); d=6+36*np.clip((near-D[q[:,0],q[:,1]])/(near-far),0,1)
box=np.nonzero(M>.5); cy=(box[0].min()+box[0].max())/2;cx=(box[1].min()+box[1].max())/2
print('animal px',np.ptp(box[0]),np.ptp(box[1]))
np.savez('points.npz',X=(q[:,1]-cx)*mm,Y=(cy-q[:,0])*mm,d=d,b=np.choose(np.digitize(T2[q[:,0],q[:,1]]+(local-g(local,2.5))[q[:,0],q[:,1]]*1.2,[.32,.62]),[.3,.62,1.]),rgb=C[q[:,0],q[:,1]],T=T2[q[:,0],q[:,1]],cx=cx,cy=cy,mm=mm,near=near,far=far)
v=np.zeros(M.shape,'u1'); v[q[:,0],q[:,1]]=255; v=cv2.dilate(v,np.ones((2,2)));
cv2.imwrite('pts.jpg',np.hstack([v,(T2*255).astype('u1'),(C@np.array([.25,.55,.2],'f4')*255).clip(0,255).astype('u1')])[::2,::2])

b=np.load('points.npz')['b'];print([(k,int((b==k).sum())) for k in (.3,.62,1.)])
