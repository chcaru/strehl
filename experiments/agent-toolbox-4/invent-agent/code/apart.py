import numpy as np,cv2,sys,subprocess
sys.path.insert(0,'code'); import parts as Q
from PIL import Image,ImageDraw,ImageFont
a=np.asarray(np.load('sc.npy',mmap_mode='r')); L=np.load('apart/labels.npy'); N=Q.names; idx={n:i+1 for i,n in enumerate(N)}
H,W=L.shape
# proof: the parts put back in their places are the picture, bit for bit
back=np.zeros_like(a); 
for n in N: m=L==idx[n]; back[m]=a[m]
print('put together again: differing values',int((back!=a).sum())); del back
S8=L[::8,::8]
def cen(n):
    y,x=np.nonzero(S8==idx[n]); return np.array([x.mean()*8+4,y.mean()*8+4])
def joint(n,par):
    A=cv2.dilate((S8==idx[n]).astype('uint8'),np.ones((5,5))); B=cv2.dilate((S8==idx[par]).astype('uint8'),np.ones((5,5))); y,x=np.nonzero(A&B)
    return np.array([x.mean()*8+4,y.mean()*8+4]) if len(x) else (cen(n)+cen(par))/2
J={n:joint(n,Q.parent[n]) for n in N if Q.parent[n]}
off={'mesonotum':np.array([0,-160.]),'pronotum':np.array([0,-560.]),'head':np.array([0,-1130.]),
 'elytron L':np.array([-420,330.]),'elytron R':np.array([420,330.]),'pygidium':np.array([0,1180.]),
 'fore femur L':np.array([-330,-560.]),'fore femur R':np.array([330,-560.]),
 'mid tibia L':np.array([-840,-60.]),'mid tibia R':np.array([840,-60.]),'hind femur L':np.array([-830,560.]),'hind femur R':np.array([830,560.])}
step={'fore tibia':230,'fore tarsus 1-3':230,'fore tarsus 4':150,'fore tarsus 5':170,'fore claw':190,'hind tibia':330,'mid tarsus 1':210,'mid claws':210,'hind tarsus 1':240,'hind claws':230}
for n in N:
    if n in off: continue
off_done=set(off)
while len(off_done)<len(N):
    for n in N:
        q=Q.parent[n]
        if n in off_done or q not in off_done: continue
        k=n[:-2]; d=cen(n)-cen(q) if k!='hind tibia' else cen(n)-J[n]
        if k=='hind tibia': d=np.array([-.55 if n[-1]=='L' else .55,.8])
        if k=='hind tarsus 1': d=J[n]-cen(q); d=np.array([d[0]*.3,abs(d[1])])
        d/=np.hypot(*d); off[n]=off[q]+d*step.get(k,165); off_done.add(n)
x0,y0,x1,y1=1e9,1e9,-1e9,-1e9; box={}
for n in N:
    y,x=np.nonzero(S8==idx[n]); b=[x.min()*8-8,y.min()*8-8,min(W,x.max()*8+24),min(H,y.max()*8+24)]; b[0]=max(0,b[0]); b[1]=max(0,b[1]); box[n]=b
    o=off[n]; x0=min(x0,b[0]+o[0]);y0=min(y0,b[1]+o[1]);x1=max(x1,b[2]+o[0]);y1=max(y1,b[3]+o[1])
print('extent',x0,y0,x1,y1)
order=['pygidium','mesonotum','head']+[n for n in N if n not in('pygidium','mesonotum','head','pronotum','elytron L','elytron R')]+['pronotum','elytron L','elytron R']
def ready(s):
    R={}
    for n in N:
        x,y,X,Y=box[n]; m=(L[y:Y,x:X]==idx[n]).astype(np.float32); c=a[y:Y,x:X].astype(np.float32)/65535*m[...,None]
        w,h=int(np.ceil((X-x)*s))+2,int(np.ceil((Y-y)*s))+2; M=np.array([[1/s,0,0],[0,1/s,0]],np.float32)
        # area averaging first, then the exact place by a small shift
        k=(X-x,Y-y); sz=(max(1,round(k[0]*s)),max(1,round(k[1]*s)))
        R[n]=(cv2.resize(c,sz,interpolation=cv2.INTER_AREA),cv2.resize(m,sz,interpolation=cv2.INTER_AREA))
    return R
def frame(R,s,cw,ch,ox,oy,t):
    out=np.zeros((ch,cw,3),np.float32); cover=np.zeros((ch,cw),np.float32)
    for n in order:
        c,m=R[n]; k=t[n] if isinstance(t,dict) else t; x=(box[n][0]+off[n][0]*k-ox)*s; y=(box[n][1]+off[n][1]*k-oy)*s
        ix,iy=int(np.floor(x)),int(np.floor(y)); M=np.float32([[1,0,x-ix],[0,1,y-iy]]); sz=(c.shape[1]+1,c.shape[0]+1)
        c2=cv2.warpAffine(c,M,sz,flags=cv2.INTER_LINEAR); m2=cv2.warpAffine(m,M,sz,flags=cv2.INTER_LINEAR)
        X0,Y0=max(ix,0),max(iy,0); X1,Y1=min(ix+sz[0],cw),min(iy+sz[1],ch)
        if X1<=X0 or Y1<=Y0: continue
        c2=c2[Y0-iy:Y1-iy,X0-ix:X1-ix]; m2=m2[Y0-iy:Y1-iy,X0-ix:X1-ix]
        o=out[Y0:Y1,X0:X1]; o*=(1-m2[...,None]); o+=c2
        cover[Y0:Y1,X0:X1]+=m2>.5
    return out,cover
def axis(img,s,ox,oy,t,alpha,val=(.62,.62,.60),ss=4):
    h,w=img.shape[:2]; big=np.zeros((h*2,w*2),'uint8')
    for n in N:
        q=Q.parent[n]
        if not q: continue
        k=t[n] if isinstance(t,dict) else t; kq=t[q] if isinstance(t,dict) else t
        A=(J[n]+off[q]*kq-[ox,oy])*s*2; B=(J[n]+off[n]*k-[ox,oy])*s*2; l=np.hypot(*(B-A))
        if l<4: continue
        u=(B-A)/l; p=0
        while p<l: e=min(p+14*s/.2,l); cv2.line(big,tuple(np.round((A+u*p)*8).astype(int)),tuple(np.round((A+u*e)*8).astype(int)),255,2,cv2.LINE_AA,3); p+=22*s/.2
    m=cv2.resize(big,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255*alpha
    m=m*(img.max(2)<.012)
    return img*(1-m[...,None])+m[...,None]*np.float32(val)
F='C:/Windows/Fonts/bahnschrift.ttf'
def font(sz,var='Light'):
    f=ImageFont.truetype(F,sz)
    try:f.set_variation_by_name(var)
    except Exception:pass
    return f
def words(im,items,foot):
    I=Image.fromarray((np.clip(im,0,1)*255).round().astype('uint8')); d=ImageDraw.Draw(I); f=font(27); g=(196,194,186)
    for (x,y,t,anchor,line) in items:
        d.text((x,y),t,font=f,fill=g,anchor=anchor)
        if line: d.line(line,fill=(150,148,142),width=1)
    y=I.size[1]-104; d.line((70,y-18,I.size[0]-70,y-18),fill=(90,90,86),width=1); f2=font(23)
    for k,t in enumerate(foot): d.text((70,y+k*31),t,font=f2,fill=(150,148,142))
    return I
def still():
    ch=2400; mx=430; my=300; s=(ch-0)/((y1-y0)+my+900); cw=int(((x1-x0)+2*mx)*s); ox=x0-mx; oy=y0-my
    print('scale',s,'size',cw,ch); R=ready(s); im,cov=frame(R,s,cw,ch,ox,oy,1.); print('places where two parts overlap',int((cov>1).sum()),'px')
    im=axis(im,s,ox,oy,1.,.85)
    P=lambda n,dx=0,dy=0:((np.array(cen(n))+off[n]-[ox,oy])*s+[dx,dy])
    B=lambda n:[(box[n][0]+off[n][0]-ox)*s,(box[n][1]+off[n][1]-oy)*s,(box[n][2]+off[n][0]-ox)*s,(box[n][3]+off[n][1]-oy)*s]
    it=[]
    b=B('head'); it.append(((b[0]+b[2])/2,b[1]-16,'head','mb',None))
    b=B('pronotum'); it.append(((b[0]+b[2])/2+34,b[1]-22,'shield (pronotum)','lb',None))
    b=B('mesonotum'); it.append(((b[0]+b[2])/2+34,b[1]-20,'scutellum','lb',None))
    b=B('elytron L'); it.append((b[0]+(b[2]-b[0])*.62,b[3]+16,'wing case','mt',None))
    b=B('pygidium'); it.append(((b[0]+b[2])/2+6,b[3]+14,'end of the abdomen','mt',None))
    for n,t,dy in (('fore tibia L','front shin',0),('fore tarsus 5 L','front foot',0),('mid tarsus 3 L','middle foot',0),('hind tibia L','hind shin',-60),('hind tarsus 3 L','hind foot, five joints',0)):
        b=B(n); y=P(n)[1]+dy; it.append((b[0]-58,y,t,'rm',(b[0]-48,y,b[0]-10,y)))
    b=B('mid tibia L'); it.append((b[0]+40,b[1]+20,'middle shin','rm',(b[0]+50,b[1]+20,b[0]+150,b[1]+20)))
    b=B('hind femur L'); it.append((b[2]-6,b[1]-14,'hind thigh','rb',None))
    b=B('mid claws L'); it.append((b[0]-4,b[3]+14,'claws','lt',None)); b=B('hind claws L'); it.append((b[2]+6,b[3]-16,'claws','lm',None))
    I=words(im,it,['Every part is the finished picture, moved, never drawn. Black: what another part hid. Drawn: dashed lines and words.',
                   f'{len(N)} parts, outlined by an agent that looked at each joint. Put back, they are the picture again, bit for bit. Names: its reading, unchecked.'])
    I.save('apart/scarab-taken-apart-2400.jpg',quality=93,subsampling=0)
def film():
    cw,ch=1080,1400; fps=30
    depth={}
    def dep(n): return 0 if not Q.parent[n] else 1+dep(Q.parent[n])
    own={n:off[n]-(off[Q.parent[n]] if Q.parent[n] else 0) for n in N}
    def ease(u): u=np.clip(u,0,1); return u*u*u*(u*(u*6-15)+10)
    sA=ch/(H+300.); sB=ch/((y1-y0)+500.); cA=np.array([W/2,H/2]); cB=np.array([(x0+x1)/2,(y0+y1)/2])
    R=ready(max(sA,sB)); sm=max(sA,sB)
    T=[1.0,4.2,2.6,3.4,1.0]; tot=sum(T)
    enc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{cw}x{ch}','-r',str(fps),'-i','-','-c:v','libx264','-preset','slow','-crf','19','-pix_fmt','yuv420p','-threads','4','-movflags','+faststart','apart/scarab-taken-apart.mp4'],stdin=subprocess.PIPE)
    keep=[]
    n_f=int(tot*fps); want=[int(q*fps) for q in (.5,2.0,2.8,3.6,4.6,6.0)]
    for i in range(n_f):
        t=i/fps
        if t<T[0]: u=0
        elif t<T[0]+T[1]: u=(t-T[0])/T[1]
        elif t<sum(T[:3]): u=1
        elif t<sum(T[:4]): u=1-(t-sum(T[:3]))/T[3]
        else: u=0
        pr={n:ease((u-.07*dep(n))/(1-.07*8)) for n in N}
        cur={}
        for n in N:
            q=n; o=np.zeros(2)
            while q: o=o+own[q]*pr[q]; q=Q.parent[q]
            cur[n]=o
        z=ease(u); s=sA**(1-z)*sB**z; c=cA*(1-z)+cB*z; ox,oy=c-np.array([cw,ch])/s/2
        out=np.zeros((ch,cw,3),np.float32)
        for n in order:
            cc,m=R[n]; r=s/sm; x=(box[n][0]+cur[n][0]-ox)*s; y=(box[n][1]+cur[n][1]-oy)*s
            ix,iy=int(np.floor(x)),int(np.floor(y)); sz=(int(cc.shape[1]*r)+2,int(cc.shape[0]*r)+2); M=np.float32([[r,0,x-ix+.5*r-.5],[0,r,y-iy+.5*r-.5]])
            c2=cv2.warpAffine(cc,M,sz,flags=cv2.INTER_LINEAR); m2=cv2.warpAffine(m,M,sz,flags=cv2.INTER_LINEAR)
            X0,Y0=max(ix,0),max(iy,0); X1,Y1=min(ix+sz[0],cw),min(iy+sz[1],ch)
            if X1<=X0 or Y1<=Y0: continue
            c2=c2[Y0-iy:Y1-iy,X0-ix:X1-ix]; m2=m2[Y0-iy:Y1-iy,X0-ix:X1-ix]; q=out[Y0:Y1,X0:X1]; q*=1-m2[...,None]; q+=c2
        f=(np.clip(out,0,1)*255).round().astype('uint8'); enc.stdin.write(f.tobytes())
        if i in want: keep.append(cv2.resize(f,(540,700),interpolation=cv2.INTER_AREA))
    enc.stdin.close(); enc.wait()
    g=np.vstack([np.hstack(keep[:3]),np.hstack(keep[3:])]); cv2.imwrite('apart/film-frames.jpg',g[...,::-1],[1,92])
if __name__=='__main__':
    still()
    if 'film' in sys.argv: film()
