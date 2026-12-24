"""python pour.py NAME X Y : a pour of focus. Every pixel of every frame is light of the stack's own planes (two neighbours, mixed when
the wanted plane falls between them); no merge, no made blur. The front runs over the animal's surface from X, Y: it climbs
nothing it cannot reach, so it comes to the leg by the joint."""
from cap import strip
import numpy as np, cv2, sys, subprocess, os, heapq
cv2.setNumThreads(4); n=sys.argv[1]; r=float(sys.argv[2]); sx,sy=int(sys.argv[3]),int(sys.argv[4]); far=float(sys.argv[5]); near=float(sys.argv[6])
A=np.load(f'../m/{n}.npy',mmap_mode='r'); K,h,w,_=A.shape; zd=np.load(f'../m/{n}-zd.npy'); z,c=np.load(f'../m/{n}-z.npy'); wh=np.load(f'../m/{n}-whole.npy'); CM=np.load(f'../m/{n}-M.npy').astype(np.float32); EXP={'scar':2.2,'stern':5.}[n]
m=cv2.medianBlur((np.clip(zd/K,0,1)*255).astype(np.uint8),61).astype(np.float32)*K/255; bad=(np.abs(zd-m)>12)&(zd<m); bad=cv2.dilate(bad.astype(np.uint8),np.ones((9,9)))>0; from two import dense
edge=cv2.GaussianBlur(np.abs(m-cv2.GaussianBlur(m,(0,0),12)),(0,0),6)>5; bad&=~edge; print('places whose plane was a stray and was taken from round them: %.2f %%'%(100*bad.mean())); zd=dense(z,np.where(bad,0,c)); zd=np.where(bad&(np.abs(zd-m)>12),m,zd).astype(np.float32); np.save(f'../m/{n}-zd2.npy',zd)
zs=cv2.GaussianBlur(cv2.medianBlur(zd,5),(0,0),1.5); zfar=cv2.GaussianBlur(zd,(0,0),18); zmid=cv2.GaussianBlur(zd,(0,0),6)
def want(off):      # far from focus the discs are wide: ask for one plane over a whole disc, or the disc breaks
    a=np.abs(off); u=np.clip(a/10,0,1); v=np.clip((a-10)/25,0,1); return (zs*(1-u)+zmid*u)*(1-v)+zfar*v+off
q=4; zq=cv2.resize(cv2.GaussianBlur(zd,(0,0),3),(w//q,h//q),interpolation=cv2.INTER_AREA); lit=cv2.resize(cv2.GaussianBlur(wh[...,1],(0,0),5),(w//q,h//q),interpolation=cv2.INTER_AREA); lo=np.percentile(lit,8)
slow=1+6*np.exp(-lit/(2.5*lo+3)); D=np.full(zq.shape,np.inf); D[sy//q,sx//q]=0; H=[(0.,sy//q,sx//q)]
while H:
    d,i,j=heapq.heappop(H)
    if d>D[i,j]: continue
    for di,dj in ((0,1),(1,0),(0,-1),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1),(1,2),(2,1),(-1,2),(2,-1),(1,-2),(-2,1),(-1,-2),(-2,-1)):
        a,b=i+di,j+dj
        if 0<=a<D.shape[0] and 0<=b<D.shape[1]:
            e=d+np.sqrt((di*di+dj*dj)*q*q+(4.*(zq[a,b]-zq[i,j]))**2)*(slow[a,b]+slow[i,j])/2
            if e<D[a,b]: D[a,b]=e; heapq.heappush(H,(e,a,b))
D=cv2.resize(cv2.GaussianBlur(D.astype(np.float32),(0,0),3),(w,h),interpolation=cv2.INTER_CUBIC); top=np.percentile(D,99.5); D=np.minimum(D,top); print('far end',top); cv2.imwrite(f'../see/{n}-dist.jpg',(255*((D/40)%1)).astype(np.uint8))
B=np.stack([np.asarray(A[k]) for k in range(K)]).clip(0,6e4).astype(np.float16)
I,J=np.mgrid[:h,:w]
def frame(p):
    p=np.clip(p,0,K-1.001); i=p.astype(int); t=(p-i)[...,None].astype(np.float32); return (B[i,I,J]*(1-t)+B[i+1,I,J]*t)
def tone(a): 
    a=np.maximum((a@CM)*EXP-.004,0); L=a.max(-1,keepdims=True); a=a*((1+L/9)/(1+L)); g=np.where(a<.0031308,12.92*a,1.055*np.maximum(a,1e-6)**(1/2.4)-.055); return (255*np.clip(g,0,1)+.5).astype(np.uint8)[...,::-1]
S=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); wide=.38*top; FW=w//2*2; FH=h//2*2; fps=30
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{FW}x{FH}','-r',str(fps),'-i','-','-c:v','libx264','-threads','4','-preset','slow','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',f'../out/{n}-pour.mp4'],stdin=subprocess.PIPE); sheet=[]
T1,T2,T3,T4=150,45,120,10       # pour, hold, drain, rest
for t in range(T1+T2+T3+T4):
    if t<T1: f=t/T1*(top+wide)-0; off=-far*S((D-f+wide)/wide) if 1 else 0
    elif t<T1+T2: off=0*D
    else: f=min(1,(t-T1-T2)/T3)*(top+wide); off=-far*(1-S((D-f+wide)/wide))
    im=tone(frame(want(off)))[:FH,:FW].copy(); st=strip(FW,[(.015,'lm','every blur here is the lens\'s own: no merge, no made blur'),(.985,'rm','182 planes')],18); im[-len(st):]=st; p.stdin.write(np.ascontiguousarray(im).tobytes())
    if t in (0,40,75,105,149,190,245,290): sheet.append(im)
p.stdin.close(); p.wait(); print(os.path.getsize(f'../out/{n}-pour.mp4')/1e6,'MB')
s=[cv2.resize(q,(600-6,round(FH*594/FW)),interpolation=cv2.INTER_AREA) for q in sheet]; s=[cv2.copyMakeBorder(q,3,3,3,3,cv2.BORDER_CONSTANT) for q in s]; cv2.imwrite(f'../out/{n}-pour-frames.jpg',np.concatenate([np.concatenate(s[:4],1),np.concatenate(s[4:],1)],0),[1,91])
