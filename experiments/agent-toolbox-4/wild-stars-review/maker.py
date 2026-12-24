"""Made glints, written by the reviewer from the optics up; shares no code with lane W1's maker or fit.
A point (or a small shape) seen through a hard round iris at 21 or 31 focus settings: field on the iris = sqrt(filling) x exp(2 pi i W);
picture = |Fourier|^2 at 4 samples a pixel, five wavelengths, laid under the glint's own shape, a square photosite, and a cubic re-placement at each plane's own fraction of a pixel."""
import numpy as np, scipy.fft as sf
PI=np.pi; G=256; DX=1/4.; F1=np.fft.fftfreq(G,DX); FY,FX=np.meshgrid(F1,F1,indexing='ij')
LINES=((.90,.12),(.95,.23),(1.,.30),(1.05,.23),(1.10,.12))
def iris(fc,_c={}):
    if fc not in _c:
        s=(np.arange(10)+.5)/10-.5; o=np.zeros((G,G)); d=F1[1]
        for a in s:
            for b in s: o+=np.hypot(FY+a*d,FX+b*d)<=fc/2
        _c[fc]=o/100
    return _c[fc]
def waves(L,x,y):
    """L: named rms waves of the usual orthonormal terms"""
    r2=x*x+y*y; s=np.sqrt; T=dict(astig0=s(6)*(x*x-y*y),astig45=s(6)*2*x*y,coma_y=s(8)*(3*r2-2)*y,coma_x=s(8)*(3*r2-2)*x,tref_y=s(8)*(3*x*x*y-y**3),tref_x=s(8)*(x**3-3*x*y*y),sph=s(5)*(6*r2*r2-6*r2+1),sph2=s(7)*(20*r2**3-30*r2*r2+12*r2-1))
    return sum((v*T[k] for k,v in L.items() if v),np.zeros_like(x))
def cubic(t): t=abs(t); return np.where(t<1,1.5*t**3-2.5*t**2+1,np.where(t<2,-.5*t**3+2.5*t**2-4*t+2,0.))
def shape(rad,tail=None):
    """the glint itself: a round spot of radius rad px; tail=(share of light, length px, angle): a streak to one side"""
    yy,xx=np.meshgrid(np.fft.fftfreq(G,1/G)*DX,np.fft.fftfreq(G,1/G)*DX,indexing='ij'); a=np.clip((rad-np.hypot(yy,xx))/DX+.5,0,1); a/=a.sum()
    if tail and tail[0]>0:
        sh,ln,an=tail; b=np.zeros_like(a)
        for t in np.linspace(0,1,13): b+=np.exp(-((yy-t*ln*np.sin(an))**2+(xx-t*ln*np.cos(an))**2)/2/.5**2)*(1-t)
        a=(1-sh)*a+sh*b/b.sum()
    return np.fft.fft2(a)
def star(js,fc,c,lens,fill=None,own=None,f0=0.,yx=(0.,0.),rad=1.4,tail=None,off=None,frac=None):
    """[planes, 64, 64] unit light, middle at pixel 32. fill(x,y) = light over the iris; own = the mirror's own bends; off[j]=(y,x) misplacement of a plane; frac[j] = the plane's own fraction of a pixel"""
    box=np.outer(np.sinc(F1),np.sinc(F1)); js=np.asarray(js,float); off=np.zeros((len(js),2)) if off is None else np.asarray(off); frac=np.zeros((len(js),2)) if frac is None else np.asarray(frac); out=0
    k=lambda t:sum(cubic(q-t)[:,None]*np.exp(2j*PI*F1[None]*(q-t)[:,None]) for q in range(-1,3))                                 # sampled at whole pixels less the fraction, then put back by the cubic: its transfer at output pixels
    ey=k(frac[:,0])*np.exp(-2j*PI*F1[None]*(yx[0]+off[:,:1])); ex=k(frac[:,1])*np.exp(-2j*PI*F1[None]*(yx[1]+off[:,1:])); S=(shape(rad,tail)*box*(DX*DX)**-1).astype(np.complex64)
    for b,wt in LINES:
        y,x=FY/(fc/b/2),FX/(fc/b/2); hole=iris(fc/b); r2=x*x+y*y; on=np.nonzero(hole); xx,yy,rr=x[on],y[on],r2[on]
        W=waves(lens,xx,yy)+(waves(own,xx,yy) if own else 0); A=hole[on]*np.sqrt(np.maximum(fill(xx,yy),0) if fill else np.ones_like(xx)); Z=np.zeros((len(js),G,G),np.complex64)
        Z[:,on[0],on[1]]=A*np.exp(2j*PI*(W+c*(js[:,None]-f0)*rr)/b); a=sf.ifft2(Z,workers=2); I=a.real**2+a.imag**2; I/=I.sum((1,2),keepdims=True)
        out=out+wt*(sf.fft2(I,workers=2)*S)
    out=sf.ifft2((out*ey[:,:,None]*ex[:,None,:]).astype(np.complex64),workers=2).real; return np.roll(out,(G//2,G//2),(1,2))[:,::4,::4]*(DX*DX)*16
def tilt(gx,gy):
    """filling with a straight slope in log light: g = stops between u=+.6 and u=-.6"""
    return lambda x,y:np.exp(np.log(2)*(gx*x+gy*y)/1.2)
def edge(t,an,soft=.12):
    """the lamp's image ends inside the iris: light only where u along the angle is over t"""
    return lambda x,y:1/(1+np.exp(-((x*np.cos(an)+y*np.sin(an))-t)/soft))+.02
def patchy(rng,stops):
    """a random smooth filling with waves of 1 to 2.5 half cycles across the iris, scaled to an SD of `stops` over the iris"""
    k=rng.normal(size=(8,2))*2.2; p=rng.uniform(0,2*PI,8); a=rng.normal(size=8); g=np.linspace(-1,1,41); Y,X=np.meshgrid(g,g,indexing='ij'); m=X*X+Y*Y<1
    f=lambda x,y:sum(ai*np.cos(ki[0]*x+ki[1]*y+pi) for ai,ki,pi in zip(a,k,p)); s=f(X,Y)[m].std(); return lambda x,y:np.exp(np.log(2)*stops*f(x,y)/s)
