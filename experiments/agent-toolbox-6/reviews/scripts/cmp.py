import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import subprocess, numpy as np, cv2
B='G:/strehl-work/tb-wild2/bundle/'
def fr(n,k):
    o=subprocess.run(['ffmpeg','-v','error','-i',B+n+'.mp4','-vf',f"select='eq(n,{k})'",'-frames:v','1','-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True).stdout
    return np.frombuffer(o,np.uint8).reshape(-1,1080,3)
def c(a,b,n):
    a=cv2.resize(a,(b.shape[1],b.shape[0]),interpolation=cv2.INTER_AREA); print(n,a.shape,'mean diff %.2f'%np.abs(a.astype(int)-b).mean(),'corr %.4f'%np.corrcoef(a.ravel(),b.ravel())[0,1]); return np.hstack([a,b])[::2,::2]
A=[c(cv2.imread('out/coast-scarab/look-009.00.png'),fr('01-the-coast-second',270),'coast'),
c(cv2.imread('out/hands-scarab/two-hands-.5.png'),cv2.imread(B+'09-it-never-lived-still.jpg'),'hands'),
]
f=cv2.imread('out/falls-scarab/falls-through-look.jpg'); print(f.shape); A.append(c(f[:, :1080] if f.shape[1]>1080 else f,fr('07-its-light-on-the-table-second',240),'falls'))
cv2.imwrite('frames/compare.jpg',np.vstack(A))
b=cv2.imread('out/coast-black/look-009.00.png'); r=cv2.imread('out/road-black/road-look.jpg'); g=cv2.imread('out/falls-black/falls-through-look.jpg'); print(b.shape,r.shape,g.shape)
h=700; cv2.imwrite('frames/black.jpg',np.hstack([cv2.resize(x,(round(x.shape[1]*h/x.shape[0]),h)) for x in (b,r,g)]))
