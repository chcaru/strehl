from pen import *; from eye import *; import sys
CORAL=(255,122,92); W,H=2400,2140; p=Page(W,H,2)
cy=np.load('G:/strehl-work/tb4-invent-agent/cy.npy',mmap_mode='r'); PHI=1.15
p.word(120,118,'Through its own eye',62,'nameI',INK); p.word(122,160,'The jewel beetle’s eye measured in its picture, and its own kind as that eye can hold it. Nobody needs to know its size.',24,'name',DIM); p.lines([[(120,192),(W-120,192)]],INK,.75,.5)
def head(x,y,n,t,s): w=p.word(x,y,n,32,'name',INK); p.word(x+w+12,y,t.upper(),19,'factM',INK,track=1); p.word(x,y+27,s,19,'fact',DIM)
K=p.k
def tile(img,x,y,w,h):
    p.a[y*K:(y+h)*K,x*K:(x+w)*K]=cv2.resize(img.astype('f4'),(w*K,h*K),interpolation=cv2.INTER_CUBIC if img.shape[0]<h*K else cv2.INTER_AREA).clip(0,1); p.lines([[(x,y),(x+w,y),(x+w,y+h),(x,y+h)]],INK,.8,.7,True)
# 1 the eye and the ball
Y=250; head(120,Y,'1','The ball','the left eye. Coral: the circle its outline lies on')
x0,y0,z=2440,560,1.5; w=h=400; e=np.load('see/limb-left.npy'); c,R,D=e[0],e[1,0],e[1,1]; T=Y+52
eye=lambda x0,y0,w,h:np.asarray(cy[y0:y0+h,x0:x0+w]).astype('f4')/65535
tile(eye(x0,y0,w,h)**.85,120,T,600,600); to=lambda q:(np.asarray(q)-[x0,y0])*z+[120,T]
t=np.radians(np.linspace(0,360,721)); C=np.c_[c[0]+R*np.cos(t),c[1]+R*np.sin(t)]; k=(C[:,0]>x0)&(C[:,0]<x0+w)&(C[:,1]>y0)&(C[:,1]<y0+h); seg=np.split(np.arange(721)[k],np.where(np.diff(np.arange(721)[k])>1)[0]+1); p.lines([to(C[s]) for s in seg],CORAL,1.3,1.); q=to(c); p.lines([[q-[8,0],q+[8,0]],[q-[0,8],q+[0,8]]],CORAL,1.,1.)
a_=np.radians(218); p.lines([[q,to(c+R*np.array([np.cos(a_),np.sin(a_)]))]],CORAL,1.,.9); m=to(c+.52*R*np.array([np.cos(a_),np.sin(a_)])); p.word(m[0]+14,m[1]-12,'R = %.0f px'%R,22,'nameI',INK)
# 2 the net
head(780,Y,'2','The net','facets, slow light taken out. Coral: the net measured there, D 6.7 px (median of the eye: 5.7)')
cx,cy_=2754,764; n=60; g=flat(np.asarray(cy[cy_-100:cy_+100,cx-100:cx+100]).astype('f4').mean(-1)); b=patch(g,100,100); s=600/n; u=cv2.resize(g[100-n//2:100+n//2,100-n//2:100+n//2],None,fx=s*K,fy=s*K,interpolation=cv2.INTER_CUBIC); tile(np.dstack([(u*.17+.42)]*3)*np.array([1,.93,.78]),780,T,600,600)
import eye as E_; print('net here',b)
def net(z,x,y,n=56):
    """the two waves again, for the drawing: the best pair near what patch() said"""
    from scipy.optimize import minimize
    h=n//2; w=z[y-h:y+h,x-h:x+h]; w=(w-w.mean())*np.outer(np.hanning(n),np.hanning(n)); yy,xx=np.mgrid[-h:h,-h:h]
    P=lambda g:abs((w*np.exp(-2j*np.pi*(g[0]*xx+g[1]*yy))).sum()); best=None
    D_,co,di=b[1],b[2],np.radians(b[3]); Q=np.array([[np.cos(di),-np.sin(di)],[np.sin(di),np.cos(di)]]); A=Q@np.diag([D_*co,D_])@Q.T
    for ro in np.radians(np.arange(0,60,1)):
        L=A@np.array([[np.cos(ro),-np.sin(ro)],[np.sin(ro),np.cos(ro)]]); G=G0@np.linalg.inv(L); v=np.prod([P(G[0]),P(G[1]),P(G[0]-G[1])])
        if best is None or v>best[0]: best=(v,G)
    G=minimize(lambda v:-np.prod([P(v[:2]),P(v[2:]),P(v[:2]-v[2:])]),best[1].ravel(),method='Nelder-Mead',options=dict(xatol=1e-5,fatol=1e-3)).x.reshape(2,2); ph=[np.angle((w*np.exp(-2j*np.pi*(q[0]*xx+q[1]*yy))).sum())/2/np.pi for q in G]
    return np.linalg.inv(G),np.array(ph)
L,ph=net(g,100,100); sv=np.linalg.svd(L@np.linalg.inv(np.linalg.inv(G0)))[1]; print('drawn net',sv)
pts=[]; 
for i in range(-9,10):
    for j in range(-9,10):
        q=L@(np.array([i,j])-ph); 
        if np.hypot(*q)<17: pts.append(q)
hexa=[]; v=np.linalg.inv(G0)@np.zeros(2); rel=L@np.linalg.inv(np.linalg.inv(G0))
for q in pts: hexa.append([q+rel@(np.array([np.cos(a0),np.sin(a0)])/3**.5) for a0 in np.radians(np.arange(0,360,60)+(0 if abs((np.linalg.inv(G0)[:,0]@[1,0]))<.9 else 30))])
O=np.array([780+300,T+300]); p.lines([[O+(np.array(q)+.5)*s for q in hh] for hh in hexa],CORAL,1.1,.85,True)
# 3 the angle
x=1440; head(x,Y,'3','The angle','spacing by radius: the scale falls out'); y=T+70
p.word(x,y,'D / R  =  5.7 / 269  =  1.2°',46,'nameI',INK)
for i,(k_,t_) in enumerate((('RIGHT EYE','measured by itself: D 5.7 px, R 297 px, 1.1°'),('CONTROL','each patch of the net also tells its own tilt. The tilt points at the middle of the'),('','circle to within 13° and 15° in the two eyes; by chance it would be 45°'),('KNOWN ANSWER','16 made eyes of 9,002 to 70,562 facets, counted from their pictures the same way:'),('','4 in 100 too few, the worst 7'),('GOOD TO','the outline is no true circle: towards the front of the head 1.3°, at the side 0.85°'),('SUPPOSED','that each facet looks straight out from the ball, and takes in as wide'),('','an angle as lies between two facets. Colours are those the camera saw, not the beetle’s'),('MEANS','one facet covers more than two full moons side by side. The angle a good'),('','human eye can part is about seventy times finer (textbook figure, 1/60°)'))):
    if k_: p.word(x,y+72+i*36,k_,17,'factM',INK,track=1)
    p.word(x+140,y+72+i*36,t_,20,'fact',DIM)
# 4 its own kind
Y2=1000; p.lines([[(120,Y2-54),(W-120,Y2-54)]],INK,.75,.5); head(120,Y2,'4','One of its own kind','each window is 32° wide. Above: the picture. Below: the same through the eye, one facet for each cell')
a=load('cy'); a=cv2.resize(a,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)**2.2; Lb=(7905-575)/2; ce=np.array([3130,4240])/2; h,w=a.shape[:2]
pyr=[a]; 
for _ in range(8): pyr.append(cv2.pyrDown(pyr[-1]))
F=16.; n=495
def see(d,TH,blur):
    """light from directions TH (deg) at d body lengths, blurred by a Gauss of `blur` deg full width at half height"""
    q=np.tan(np.radians(TH))*d*Lb+ce; sig=np.radians(blur/2.355)*d*Lb; l=int(np.clip(np.floor(np.log2(max(sig,.7)/1.5)),0,8)); I=pyr[l]; f=2**l; r=np.sqrt(max((sig/f)**2-.5,0)); I=cv2.GaussianBlur(I,(0,0),r,borderType=cv2.BORDER_CONSTANT) if r>.3 else I
    return cv2.remap(I,(q[...,0]/f).astype('f4'),(q[...,1]/f).astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
gx,gy=np.meshgrid((np.arange(n*2)+.5)/n*F-F,(np.arange(n*2)+.5)/n*F-F); TH=np.dstack([gx,gy])
for i,d in enumerate((1.5,3,6,12)):
    X=120+i*555; tile(see(d,TH,2*F/n/2)**(1/2.2),X,Y2+60,495,495)
    # hexagons: nearest centre
    r3=3**.5/2; j=np.round(gy/(PHI*r3)); best=None
    for dj in (-1,0,1):
        J=j+dj; ox=(J%2)*.5; I_=np.round(gx/PHI-ox)+ox; c_=np.dstack([I_*PHI,J*PHI*r3]); dd=((c_-TH)**2).sum(-1)
        if best is None: best=(dd,c_)
        else: k=dd<best[0]; best=(np.where(k,dd,best[0]),np.where(k[...,None],c_,best[1]))
    v=see(d,best[1],PHI)**(1/2.2); edge=np.zeros(v.shape[:2],bool); b2=best[1]; edge[1:]|=(b2[1:]!=b2[:-1]).any(-1); edge[:,1:]|=(b2[:,1:]!=b2[:,:-1]).any(-1); v=np.where(edge[...,None],v*.8,v); tile(v,X,Y2+585,495,495)
    ang=np.degrees(2*np.arctan(.5/d)); p.word(X,Y2+585+495+32,'%s body lengths away'%('%g'%d),24,'nameI',INK); p.word(X+495,Y2+585+495+32,'%.0f facets long'%(ang/PHI),19,'fact',DIM,'rs')
p.save('out/through-its-eye-2400.jpg',92)
