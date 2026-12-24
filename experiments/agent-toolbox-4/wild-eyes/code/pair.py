"""python pair.py NAME r : the finished pair. Engine's finished linear master, moved by the measured plane of focus; every
glint scaled by its own light at that place in the aperture (views.py). Crossed eyes, red-cyan, swing film."""
from gain import *; from two import warp; import sys, subprocess, os; from cap import strip
n=sys.argv[1]; r=float(sys.argv[2]); U=np.array([-.8,-.7,-.6,-.45,-.3,-.15,0,.15,.3,.45,.6,.7,.8]); z,c=np.load(f'../m/{n}-z.npy'); zd=np.load(f'../m/{n}-zd2.npy'); k0=float(np.median(z[c>.5])); M=np.maximum(np.load(f'../m/{n}-master.npy'),0); H,W=M.shape[:2]; h,w=zd.shape
zs=cv2.medianBlur(zd,5); zs=cv2.GaussianBlur(zs,(0,0),1.5); zf=cv2.resize(zs,(W,H),interpolation=cv2.INTER_LINEAR); front=float(np.percentile(zs,99)); back=float(np.percentile(z[c>.5],1))
V=np.load(f'../m/{n}-views.npy'); e=np.stack([energy(v,zd,r,(u,0.),k0,sig=1.6) for v,u in zip(V,U)]); eps=np.percentile(e[6],45); LG=.5*np.log2((e+eps)/(e[6]+eps)); LG=np.stack([cv2.GaussianBlur(q,(0,0),.7) for q in LG]); LG=(LG/.79).clip(-2.5,2.5); np.save(f'../m/{n}-lg.npy',LG); print(n,'stops of gain at +-.6, 1 5 50 95 99:',np.percentile(LG[[2,10]],[1,5,50,95,99]).round(2),'range of depth',back,front,'planes; parallax between the eyes',round(2*r*1.2*(front-back),1),'full-size px of',W)
EXP={'scar':3.,'stern':7.}[n]
BRIGHT=np.clip((cv2.GaussianBlur(cv2.resize(M.max(-1),(w,h),interpolation=cv2.INTER_AREA),(0,0),.8)*EXP-.12)/.4,0,1)      # only what shines is scaled: on dull skin the measure is smudged by its neighbours
def tone(a,s=1.):
    a=np.maximum(a*EXP-.004,0); L=a.max(-1,keepdims=True); f=L*(1+L/400)/(1+L); a=a*f/np.maximum(L,1e-6); g=np.where(a<.0031308,12.92*a,1.055*np.maximum(a,1e-6)**(1/2.4)-.055); return np.clip(g,0,1)
def gain(u): 
    i=int(np.clip(np.searchsorted(U,u)-1,0,len(U)-2)); t=(u-U[i])/(U[i+1]-U[i]); return (LG[i]*(1-t)+LG[i+1]*t)*BRIGHT
def view(u,glints=True,scale=1.):
    s=M
    if glints: s=M*(2**cv2.resize(gain(u),(W,H),interpolation=cv2.INTER_LINEAR))[...,None]
    v=warp(s,zf,2*r,(u,0.),front); return v[24:-24,60:-60]
def u8(a): return (255*a+.5).astype(np.uint8)[...,::-1]
if __name__=='__main__':
    L,R=view(-.6),view(.6); np.save(f'../m/{n}-L.npy',L); np.save(f'../m/{n}-R.npy',R); Lf,Rf=view(-.6,False),view(.6,False)
    fit=lambda a,wd:cv2.resize(a,(wd,round(a.shape[0]*wd/a.shape[1])),interpolation=cv2.INTER_AREA)
    def pair(a,b): a,b=u8(tone(fit(a,1192))),u8(tone(fit(b,1192))); p=np.concatenate([a,np.zeros((len(a),16,3),np.uint8),b],1); return np.concatenate([p,strip(2400,[(.248,'mm','right eye'),(.752,'mm','left eye'),(.01,'lm','cross your eyes'),(.99,'rm','views reckoned from one stack')])],0)
    cv2.imwrite(f'../out/{n}-pair-crossed-2400.jpg',pair(R,L),[1,92]); cv2.imwrite(f'../out/{n}-pair-crossed-same-glints-2400.jpg',pair(Rf,Lf),[1,92])
    g=lambda a:tone(a)@np.array([.3,.59,.11]); a,b=(np.clip(1.15*g(q),0,1) for q in (L,R)); an=np.stack([a,b,b],-1); an=u8(cv2.resize(an.astype(np.float32),None,fx=2340/max(an.shape),fy=2340/max(an.shape),interpolation=cv2.INTER_CUBIC).clip(0,1)); cv2.imwrite(f'../out/{n}-red-cyan-2400.jpg',np.concatenate([an,strip(an.shape[1],[(.01,'lm','red glass on the left eye'),(.99,'rm','views reckoned from one stack')])],0),[1,92])
    fw=1080; T=60; os.makedirs('../temp/f',exist_ok=True)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{fw}x{round(L.shape[0]*fw/L.shape[1])//2*2}','-r','30','-i','-','-vf','loop=loop=3:size=60:start=0','-c:v','libx264','-threads','4','-preset','slow','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',f'../out/{n}-swing.mp4'],stdin=subprocess.PIPE); fr=[]
    for t in range(T):
        f=u8(tone(fit(view(.8*np.sin(2*np.pi*t/T)),fw))); st=strip(fw,[(.015,'lm','moved: the view walks from side to side inside the lens'),(.985,'rm','one stack')],20); f=f[:f.shape[0]//2*2].copy(); f[-len(st):]=st; p.stdin.write(f.tobytes()); fr.append(f) if t in (15,0,45) else 0
    p.stdin.close(); p.wait(); cv2.imwrite(f'../out/{n}-swing-frames.jpg',np.concatenate([cv2.resize(q,(790,round(q.shape[0]*790/q.shape[1])),interpolation=cv2.INTER_AREA) for q in (fr[2],fr[0],fr[1])],1),[1,92]); print(os.path.getsize(f'../out/{n}-swing.mp4')/1e6,'MB')
