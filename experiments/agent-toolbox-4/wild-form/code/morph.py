"""Form and skin taken apart: the skin of one beetle on any form between the two. Every pixel it gives was MOVED."""
from pair import *; from pen import *
import cv2; cv2.setNumThreads(4)
B_=dict(cy=(CY,fa,ga),sc=(SC,fb,gb)); CUTS={}
sys.path.append('G:/strehl-work/tb4-synth/code')
import re
_t=open('G:/strehl-work/tb4-synth/code/pose.py',encoding='utf-8').read(); CUT=eval(re.search(r"^CUT=(\{.*?\]\)\})",_t,re.S|re.M).group(1))   # the leg outlines of the lane on synthetic work
DS=2                                                   # skins are held at half size
def skins(k):
    """trunk layer and six leg layers, each colour times its own mask"""
    im=load(k); im=cv2.resize(im,None,fx=1/DS,fy=1/DS,interpolation=cv2.INTER_AREA); h,w=im.shape[:2]; B,f_,g_=B_[k]
    ol=np.round(outline(PA if k=='cy' else PB,ix)/DS*16).astype(np.int32); t=np.zeros((h,w),'u1'); cv2.fillPoly(t,[ol],255,cv2.LINE_AA,4); core=cv2.dilate(t,np.ones((9,9),'u1'))
    legs={}
    if k=='cy':
        rest=np.ones((h,w),'f4')
        for n,(L,R) in CUT.items():
            for z,q in (('L',L),('R',R)):
                m=np.zeros((h,w),'u1'); q=np.array(q,float); s=1 if z=='L' else -1; q=q+np.where((abs(q[:,:1]-3150)<1500) & (np.arange(len(q))[:,None]<2),np.array([[s*260,0]]),0); cv2.fillPoly(m,[np.round(q/DS*16).astype(np.int32)],255,cv2.LINE_AA,4); legs[n+z]=m.astype('f4')/255
                rest=np.minimum(rest,1-m.astype('f4')/255)
        trunk_=np.maximum(rest,core.astype('f4')/255)
    else:
        lab=np.load('G:/strehl-work/tb4-invent-agent/apart/labels.npy',mmap_mode='r')[::DS,::DS][:h,:w]; from parts import names
        rest=np.ones((h,w),'f4')
        for n,key in (('front','fore'),('middle','mid '),('hind','hind')):
            for z in 'LR':
                ids=[i+1 for i,q in enumerate(names) if q.startswith(key) and q.endswith(' '+z)]; m=cv2.GaussianBlur(np.isin(lab,ids).astype('f4'),(0,0),.7); legs[n+z]=m; rest=np.minimum(rest,1-m)
        trunk_=np.maximum(rest,(cv2.erode(t,np.ones((5,5),'u1'))>0)*0.)
    al=core.astype('f4')/255 if k=='cy' else cv2.dilate((im.max(-1)>.02).astype('u1'),np.ones((5,5),'u1'))*(core>0)*trunk_
    return dict(whole=im,alpha=al.astype('f4'),trunk=im*trunk_[...,None],legs={n:im*m[...,None] for n,m in legs.items()},g=g_,B=B,f=f_)
def chain(B,f_,leg): return f_(B['legs'][leg][:-1])    # the claw follows the last joint of the foot
def pose(P,Q,t):
    """bones turned and lengthened evenly from P to Q; the base goes straight"""
    z=lambda X:X@np.array([1,1j]); p,q=np.diff(z(P)),np.diff(z(Q)); ang=np.angle(q/p); r=abs(q)/abs(p); s=p*np.exp(1j*ang*t)*r**t
    c=np.r_[0,np.cumsum(s)]+z(P)[0]*(1-t)+z(Q)[0]*t; return np.stack([c.real,c.imag],1)
def mls(V,q,p,pw=2.):
    zq,zp=q@np.array([1,1j]),p@np.array([1,1j]); v=V@np.array([1,1j]); w=1/(abs(v[:,None]-zq)**2+2e-6)**pw; W=w.sum(1); mq=(w@zq)/W; mp=(w@zp)/W
    dq=zq-mq[:,None]; s=(w*(zp-mp[:,None])*np.conj(dq)).sum(1)/(w*abs(dq)**2).sum(1); o=s*(v-mq)+mp; return np.stack([o.real,o.imag],1)
def dense(P,Q,step=.012):
    a_,b_=[],[]
    for i in range(len(P)-1):
        n=max(2,int(np.hypot(*(P[i+1]-P[i]))/step)); u=np.arange(n)[:,None]/n; a_.append(P[i]+(P[i+1]-P[i])*u); b_.append(Q[i]+(Q[i+1]-Q[i])*u)
    return np.vstack(a_+[P[-1:]]),np.vstack(b_+[Q[-1:]])
class Stage:
    def __init__(s,w,h,S,o,st=6):
        s.w,s.h,s.S,s.o,s.st=w,h,S,np.array(o,float),st; gx,gy=np.meshgrid(np.arange(0,w+st,st,float),np.arange(0,h+st,st,float)); s.sh=gx.shape; s.Y=(np.stack([gx,gy],-1).reshape(-1,2)-s.o)/S
    def to(s,Y): return np.asarray(Y)*s.S+s.o
    def up(s,a,how=cv2.INTER_LINEAR): return cv2.warpAffine(a.reshape(s.sh).astype('f4'),np.array([[1/s.st,0,0],[0,1/s.st,0]]),(s.w,s.h),flags=how|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    def fetch(s,img,X): 
        z=max(1.,.9*(6700 if img.shape[0]<4400 else 4695)/DS/s.S*.6)
        return cv2.remap(img,s.up((X[:,0]+.5)/DS-.5),s.up((X[:,1]+.5)/DS-.5),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
def wear(K,other,t,stage,miss=.003):
    """skin K on the form a share t of the way to the other beetle"""
    own=(a if K['B'] is CY else b); oth=(b if K['B'] is CY else a); c=own*(1-t)+oth*t
    if t<1e-6: X=K['g'](stage.Y); return stage.fetch(K['whole'],X),c       # the captured picture, resampled and nothing else
    else:
        lo,hi=1e-6,1e-1
        for _ in range(12):
            l=np.sqrt(lo*hi); F=Spline(c,own,l); lo,hi=(l,hi) if rms(F(c)-own)<miss else (lo,l)
        X=K['g'](F(stage.Y))
    X0=X; T=stage.fetch(K['trunk'],X); out=np.zeros_like(T); Bo,fo=other
    for n,img in K['legs'].items():
        P,Q=chain(K['B'],K['f'],n),chain(Bo,fo,n); R=pose(P,Q,t) if t>1e-6 else P; dq,dp=dense(R,P)
        d=np.sqrt(((stage.Y[:,None]-dq[None,::2])**2).sum(-1).min(1)); k=d<.2; X=np.full((len(stage.Y),2),-1e5); X[k]=K['g'](mls(stage.Y[k],dq,dp)); 
        near=stage.up((d<.19).astype('f4')); L=stage.fetch(img,np.where(k[:,None],X,-9999.))*np.where(near>.99,1,0)[...,None]; out=np.maximum(out,L)
    m=stage.fetch(K['alpha'],X0)[...,None]
    return np.maximum(T,out*(1-m)),c
if __name__=='__main__':
    kc,ks=skins('cy'),skins('sc'); st=Stage(1000,1100,560,(500,170))
    r=np.vstack([np.hstack([wear(kc,(SC,fb),t,st)[0] for t in (0,.5,1)]),np.hstack([wear(ks,(CY,fa),t,st)[0] for t in (0,.5,1)])])
    cv2.imwrite('see/morph.jpg',(r[...,::-1].clip(0,1)*255).astype('u1'),[1,90])
