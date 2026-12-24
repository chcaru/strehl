# How much of the change from the plain picture to a developed version is one curve, broad light, or the rest?
# Lightness (CIE L*) only, inside the animal, on the 2,400 px pictures of the three develop records.
# Run: python parts.py <repository>/experiments/agent-develop-2026-12-24     (80 seconds, no graphics card)
# Three planted changes run first and must come back as a curve, as broad light and as rest; else trust nothing.
# Which way it is fooled: the fitted curve takes all it can, so its share is an upper figure; hue is not counted.
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as N
W=sys.argv[1].rstrip('/\\')+'/'
S=W+'sternocera/third-master/'; G=W+'scarab/pictures/'; C=W+'cyphogastra/'
def lab(p,size=None):
    im=Image.open(p).convert('RGB')
    if size: im=im.resize(size,Image.LANCZOS)
    a=np.asarray(im,np.float32)/255
    a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
    M=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]],np.float32)
    x=a@M.T/np.array([.95047,1,1.08883],np.float32)
    f=np.where(x>.008856,np.cbrt(x),7.787*x+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def register(a,b):   # whole-pixel shift by phase correlation of L
    F=np.fft.rfft2(a); H=np.fft.rfft2(b); X=F*np.conj(H); r=np.fft.irfft2(X/(np.abs(X)+1e-6),s=a.shape)
    i=np.unravel_index(r.argmax(),r.shape); return [k-n if k>n//2 else k for k,n in zip(i,a.shape)]
def curve(x,y,bins=120):     # rising curve through bin medians
    q=np.unique(np.quantile(x,np.linspace(0,1,bins+1))); i=np.clip(np.searchsorted(q,x)-1,0,len(q)-2)
    cx=np.array([np.median(x[i==k]) for k in range(len(q)-1) if (i==k).any()])
    cy=np.array([np.median(y[i==k]) for k in range(len(q)-1) if (i==k).any()])
    return np.interp(x,cx,np.maximum.accumulate(cy))
def broad(d,m,s):
    return N.gaussian_filter(np.where(m,d,0),s)/np.maximum(N.gaussian_filter(m.astype(np.float32),s),1e-3)
def one(name,bar,ver,plant=None,SIG=.02):
    a=lab(bar); h,w=a.shape[:2]; b=lab(ver,(w,h)) if plant is None else plant(a.copy()); sh=register(a[...,0],b[...,0]); b=np.roll(b,sh,(0,1))
    m=N.binary_opening(N.binary_closing((a[...,0]>1.5)|(b[...,0]>1.5),iterations=6),iterations=2)
    L,l=a[...,0],b[...,0]; tot=np.mean((l-L)[m]**2); fit=np.zeros_like(L); fit[m]=curve(L[m],l[m])
    r=l-fit; one=np.mean(r[m]**2); s=SIG*max(h,w); g=broad(r,m,s); two=np.mean((r-g)[m]**2)
    ca,cb=np.hypot(a[...,1],a[...,2]),np.hypot(b[...,1],b[...,2])
    # chroma at like lightness: compare medians of pixels shown at L* 15..35 and 45..75
    def ch(L,c,lo,hi): k=m&(L>lo)&(L<hi); return np.median(c[k])
    fine=lambda x:np.std((x-N.gaussian_filter(x,3))[m])
    print(f'{name:28s} shift {sh} rmsL {tot**.5:5.1f}  one curve {100*(1-one/tot):3.0f}%  broad light {100*(one-two)/tot:3.0f}%  rest {100*two/tot:3.0f}% (rms {two**.5:4.1f})'
      f'  median L {np.median(L[m]):4.1f}->{np.median(l[m]):4.1f}  chroma@15-35 {ch(L,ca,15,35):4.1f}->{ch(l,cb,15,35):4.1f}  @45-75 {ch(L,ca,45,75):4.1f}->{ch(l,cb,45,75):4.1f}  fine {fine(L):4.1f}->{fine(l):4.1f}')

def p_curve(b): b[...,0]=100*(np.clip(b[...,0],0,100)/100)**.7; return b
def p_map(b): h,w=b.shape[:2]; b[...,0]=np.where(b[...,0]>1.5,b[...,0]+12*np.sin(np.linspace(0,6.28,w))[None],b[...,0]); return b
def p_fine(b): r=np.random.default_rng(1); b[...,0]+=r.normal(0,5,b.shape[:2])*(b[...,0]>1.5); return b
for n,p in (('plant: a curve',p_curve),('plant: a broad map',p_map),('plant: fine grain',p_fine)): one(n,C+'bar-2400.jpg',None,p)
for g in (.01,.05):
    print('blur',g); one('St *',S+'bar-2400.jpg',S+'b-deep-2400.jpg',None,g); one('sc *',G+'scarab-bar-2400.jpg',G+'captured-light/scarab-A2-2400.jpg',None,g); one('cy *',C+'bar-2400.jpg',C+'c-finished-2400.jpg',None,g)
print('blur .02')
one('Sternocera  B-deep *',S+'bar-2400.jpg',S+'b-deep-2400.jpg')
one('Sternocera  B',S+'bar-2400.jpg',S+'b-2400.jpg')
one('scarab  A2 *',G+'scarab-bar-2400.jpg',G+'captured-light/scarab-A2-2400.jpg')
one('scarab  A3',G+'scarab-bar-2400.jpg',G+'captured-light/scarab-A3-2400.jpg')
one('scarab  B',G+'scarab-bar-2400.jpg',G+'scarab-B-2400.jpg')
one('Cyphogastra C finished *',C+'bar-2400.jpg',C+'c-finished-2400.jpg')
one('Cyphogastra A',C+'bar-2400.jpg',C+'a-captured-2400.jpg')
one('Cyphogastra B',C+'bar-2400.jpg',C+'b-lacquer-2400.jpg')
