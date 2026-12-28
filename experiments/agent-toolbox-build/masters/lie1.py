import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, pathlib, numpy as np, cv2, tifffile
W='G:/strehl-work/'
GL=W+'qf-scarabglints/out/'
N=str(next(pathlib.Path(W+'qf-scarabglints/whole/green-scarab').glob('hand-*/master.tiff')))
C=W+'qf-pitcard/whole/scarab-cure3/master.tiff'; T=W+'qf-pitcard/whole/scarab-unset/master.tiff'
WIN={'scarab-1':'scarab','scarab-2':'300be2a2eb35247acef07706','scarab-3':'0d51e8906c6fe35784abf9c0'}
def where(n):
    a=json.load(open(W+'tb3-window/store3/'+WIN[n]+'/window.json')); r=[2*v for v in a['rect']]; g=[2*v for v in a['grid']]
    l,t=(256 if r[0] else 0),(256 if r[1] else 0); ri,q=(256 if r[0]+r[2]<g[0] else 0),(256 if r[1]+r[3]<g[1] else 0)
    x,y,w,h=r[0]+l,r[1]+t,r[2]-l-ri,r[3]-t-q
    # one quarter turn left: upright x = y, upright y = W-x-w
    return y, g[0]-x-w, h, w     # x0,y0,wide,high upright
def strip(f,x,y,w,h):
    return np.array(np.rot90(tifffile.memmap(f,mode='r'),1)[y:y+h,x:x+w],np.float32)
def moved(v,by=.1):
    f=np.fft.rfftfreq(v.shape[1]).astype(np.float32); return np.stack([np.fft.irfft(np.fft.rfft(v[...,k],axis=1)*np.exp(-2j*np.pi*f*by),n=v.shape[1],axis=1).astype(np.float32) for k in range(3)],-1)
def shift(p,q):
    p,q=(np.sqrt(np.maximum(v[...,1],0)) for v in (p,q)); gy,gx=np.gradient((p+q)/2); t=p-q
    A=np.array([[(gx*gx).sum(),(gx*gy).sum()],[(gx*gy).sum(),(gy*gy).sum()]],float); return np.linalg.solve(A,[(gx*t).sum(),(gy*t).sum()])
blur=lambda a,s: cv2.GaussianBlur(a,(0,0),s)
R=5
pairs=[(i,j) for i in range(R+1) for j in range(R+1)]
def basis(f):
    out=[]
    for i,j in pairs:
        k=np.zeros((2*R+1,2*R+1),np.float32)
        for a in {i,-i}:
            for b in {j,-j}: k[R+a,R+b]=1
        k/=k.sum()
        if (i,j)!=(0,0): k[R,R]-=1          # no change of the sum
        out.append(cv2.filter2D(f,-1,k))
    return out
def ask(m,f):
    """m the master's cut, f the fold"""
    d=m-f; a=np.abs(d); s=np.s_[::3,::3]
    gl=cv2.dilate((np.maximum(m.max(2),f.max(2))>.6).astype(np.uint8),cv2.getStructuringElement(2,(17,17)))>0
    out={'all':np.quantile(a[s],.99),'away':np.quantile(a[~gl][::7],.99),'near':np.quantile(a[gl][::3],.99) if gl.any() else 0,'most':a.max()}
    lit=(f[...,1]>.02)&~gl; out['light']=float(np.median(m[lit][:,1]/f[lit][:,1])); out['shift']=np.hypot(*shift(f,m))
    # kernel share, green, away from glints (12 px)
    far=cv2.erode((~gl).astype(np.uint8),np.ones((9,9)))>0
    i,j=np.indices(far.shape)//40; odd=((i+j)%2==0)
    sh=[]
    for c in range(3):
        B=basis(f[...,c]); w=1/np.maximum(f[...,c],.002)**.5
        X=lambda on: np.stack([(b*w)[on][::5] for b in B],1).astype(np.float64)
        y=lambda on: (d[...,c]*w)[on][::5].astype(np.float64)
        k=np.linalg.lstsq(X(far&odd),y(far&odd),rcond=None)[0]; t=far&~odd; e=y(t); r=e-X(t)@k
        sh.append(1-(r**2).sum()/(e**2).sum())
    out['kernel']=np.round(sh,3)
    # smooth light, relative
    b=blur(d,6)[::8,::8]; g=blur(f,6)[::8,::8]; ok=~(blur(gl.astype(np.float32),6)[::8,::8]>.02)&(g.min(2)>.002)
    out['smooth']=np.quantile(np.abs(b[ok])/g[ok],[.5,.99])
    # per cell: rms of d against rms of the fine drawing of f + a floor
    hp=lambda v: v-blur(v,3)
    h,w_=(n//40*40 for n in d.shape[:2]); cell=lambda v: np.sqrt((v[:h,:w_]**2).reshape(h//40,40,w_//40,40,3).mean((1,3,4)))
    q=cell(d)/(cell(hp(f))+1e-4); out['cell']=np.quantile(q,[.5,.9,.99,1])
    return out
if __name__=='__main__':
    for n in WIN:
        x,y,w,h=where(n); F={k:np.load(GL+f'{k}2-{n}.npy',mmap_mode='r') for k in('both','on','cure')}
        assert F['both'].shape[:2]==(h,w),(F['both'].shape,h,w)
        cut=np.s_[256:-256,256:-256]; f={k:np.array(v[cut]) for k,v in F.items()}
        g=lambda p: strip(p,x+256,y+256,w-512,h-512)
        n_,c_=g(N),g(C)
        patch=n_.copy(); patch[200:500,200:500]=c_[200:500,200:500]
        patch2=c_.copy(); patch2[200:500,200:500]=n_[200:500,200:500]
        for what,m,ff in (('RIGHT cure/cure',c_,f['cure']),('RIGHT N/both, other restoration',n_,f['both']),('N/on (whole missing)',n_,f['on']),('N/cure',n_,f['cure']),('cure/both',c_,f['both']),
            ('today/cure',g(T),f['cure']),('N moved .1',moved(n_),f['both']),('N .4% brighter',n_*1.004,f['both']),('N 1% brighter',n_*1.01,f['both']),('N with 300 px of the cure',patch,f['both']),('cure with 300 of N',patch2,f['cure']),('cure moved .1',moved(c_),f['cure'])):
            o=ask(m,ff); print(n,f'{what:<34}',' '.join(f'{k} {np.array2string(np.asarray(v),precision=5,suppress_small=True)}' for k,v in o.items()),flush=True)
