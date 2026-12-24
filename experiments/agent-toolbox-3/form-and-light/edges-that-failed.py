"""A first try that failed, kept as it was run: surroundings with hard edges (two panels, one long lamp, a window, leaves). -> out/t5.jpg"""
from kit import *
from form import *
from light import *
name='st'; ev=2.6
F=form(name); m=F['m']; a=picture(name); H=a.shape[:2]
P=present(a,F,9); al=matte(a,F)[...,None]; X=patches(a,F,P,over=.5)
med=np.median(P[m])
U=lambda q: up(np.asarray(q,np.float32),H,m)
G=lambda q: U(q)[...,None]
B=a*2**G(np.clip(med+.6-P,-6,5)-X)*al
n=calm(F,5.0); nn=U(n); nn/=np.linalg.norm(nn,axis=-1,keepdims=True)
r=mirror(nn); ze=np.degrees(np.arccos(np.clip(r[...,2],-1,1))); az=np.degrees(np.arctan2(-r[...,1],r[...,0]))
inc=ze/2
# the shell's own colour by angle, from its two reflections (round 2, relight.json)
t=np.clip((inc-19)/10,-.6,1.6)[...,None]
col=np.stack([np.full(inc.shape,.02),np.ones(inc.shape),np.clip(.38+.68*t[...,0],.1,1.6)],-1)
col/= (col@Y)[...,None]
# the shell: colour green to blue, not the orange legs: by hue of the light round the place
s4=cv2.GaussianBlur(a,(0,0),14); shell=step(s4[...,1]/np.maximum(s4[...,0],1e-6),.85,1.25)
L=np.maximum(a@Y,1e-6); low=cv2.GaussianBlur(np.log2(L),(0,0),9); det=2**np.clip((np.log2(L)-low)*.55,-2.2,1.6)
rng=np.random.default_rng(4)
def noise(scale):
    g=rng.standard_normal((720//scale+3,1440//scale+3)); return cv2.resize(g,(1440,720),interpolation=cv2.INTER_CUBIC)
def look(E,blur):   # E: a surrounding, zenith 0..180 down, azimuth 360 across
    E=cv2.GaussianBlur(np.hstack([E,E,E]),(0,0),blur)[:,1440:2880]
    return cv2.remap(E.astype(np.float32),((az+180)*4).astype(np.float32),(ze*4).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
Z,A=np.mgrid[0:720,0:1440]/4.; A-=180
D=np.stack([np.sin(np.radians(Z))*np.cos(np.radians(A)),-np.sin(np.radians(Z))*np.sin(np.radians(A)),np.cos(np.radians(Z))],-1)
two=panel(D,48,180,38,110)+panel(D,48,0,38,110)
one=panel(D,42,150,30,120)+.25*panel(D,70,-10,20,120)
win=sum(panel(D,z,w,17,17,3) for z in (26,46) for w in (125,150)) 
w2=np.zeros(Z.shape)
c0=way(40,140); u=np.cross([0,0,1.],c0); u/=np.linalg.norm(u); v=np.cross(c0,u); f=D@c0
px,py=np.degrees(np.arctan2(D@u,f)),np.degrees(np.arctan2(D@v,f))
for i in (-1,1):
    for j in (-1,0,1): w2+=step(11-np.abs(px-i*12.5),-.8,.8)*step(9.5-np.abs(py-j*21),-.8,.8)*(f>0)
can=noise(60)+.8*noise(28)+.6*noise(12)+.4*noise(6); can=step(can,.55,.8)*step(95-Z,0,12)*(.5+.5*step(Z,0,50))
arms={'two panels':(two,16,.55),'one long lamp':(one,10,.7),'window':(w2,3.0,.8),'leaves':(can,3.0,.8)}
c=lambda q: small(q,1100)
g=[c(show(a,ev)),c(show(B,ev))]
for k,(E,b,p) in arms.items():
    R=look(E,b)[...,None]*col*det[...,None]*shell[...,None]*al*(1-.0*t)
    g.append(c(show(B*.55+R*p*.055,ev)))
save(f'{OUT}/t5.jpg',np.vstack([row(g[:3]),row(g[3:])]))
