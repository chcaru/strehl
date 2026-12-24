"""The close stack placed on the whole weevil: one similarity from matched features."""
import tifffile, numpy as np, cv2, json
cv2.setNumThreads(1)
W='C:/Users/chris/Pictures/Strehl/strehl-1795462016034-76572-0/master.tiff'
C='C:/Users/chris/Pictures/Strehl/strehl-1795477911678-55588-0/master.tiff'
w=tifffile.memmap(W,mode='r'); c=tifffile.memmap(C,mode='r')
def g8(a):
    l=a@np.array([.3,.6,.1],'f4'); l=np.clip(l/np.percentile(l,99),0,1)**.45
    return (l*255).astype('u1')
def binx(a,s): h,wd=a.shape[0]//s*s,a.shape[1]//s*s; return np.array(a[:h,:wd]).reshape(h//s,s,wd//s,s,3).mean((1,3))
# close tile binned 3, whole at 1: roughly equal
rows=[]
cs=np.concatenate([binx(np.array(c[y:y+600]),3) for y in range(0,6336-300,600)])
gc=g8(cs)
ws=np.concatenate([binx(np.array(w[y:y+600]),1)*1 for y in range(0,6336-300,600)])
gw=g8(ws)
clahe=cv2.createCLAHE(3,(16,16)); gc=clahe.apply(gc); gw=clahe.apply(gw)
s=cv2.SIFT_create(60000,contrastThreshold=.02)
kc,dc=s.detectAndCompute(gc,None); kw,dw=s.detectAndCompute(gw,None)
print(len(kc),len(kw))
m=cv2.FlannBasedMatcher(dict(algorithm=1,trees=4),dict(checks=64)).knnMatch(dc,dw,k=2)
good=[a for a,b in m if a.distance<.8*b.distance]
P=np.float32([kc[a.queryIdx].pt for a in good]); Q=np.float32([kw[a.trainIdx].pt for a in good])
P=(P+.5)*3-.5
A,inl=cv2.estimateAffinePartial2D(P,Q,ransacReprojThreshold=6,maxIters=200000,confidence=.9999)
sc=np.hypot(A[0,0],A[1,0]); print('good',len(good),'inliers',int(inl.sum()),'scale',sc,'ratio',1/sc,'rot',np.degrees(np.arctan2(A[1,0],A[0,0])),A.tolist())
B,inl2=cv2.estimateAffine2D(P,Q,ransacReprojThreshold=4,maxIters=200000,confidence=.9999)
print('affine inl',int(inl2.sum()),'svd',np.linalg.svd(B[:,:2])[1].tolist())
r=np.linalg.norm((P@A[:,:2].T+A[:,2])-Q,axis=1)[inl[:,0]>0]; print('residual px of the whole, median',np.median(r))
json.dump(dict(A=A.tolist(),inliers=int(inl.sum()),good=len(good)),open('regclose.json','w'))
