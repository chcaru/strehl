"""The model: a point seen through one lens at many focus settings.
 pupil   P(u) = lens edge * star's own light over the pupil (log amplitude, slopes and curves) ; |u| <= 1
 phase   W(u) = lens (shared Zernike terms, waves of green) + star (place, focus, two bends) + slope c * plane * |u|^2
 picture = |FT|^2 * photosite * gather * a small gaussian (the star's own size) ; then a flat, sloping ground a plane and one brightness a plane, both solved for."""
import numpy as np, torch
torch.set_num_threads(4); PI=np.pi; M=128                      # grid of half pixels
f1=torch.fft.fftfreq(M,.5)                                     # cycles a pixel
FY,FX=torch.meshgrid(f1,f1,indexing='ij')
NAMES=['astig 0','astig 45','coma y','coma x','trefoil y','trefoil x','spherical','astig2 0','astig2 45','tetra 0','tetra 45','sph 2']
def zern(x,y):
    r2=x*x+y*y; s=np.sqrt
    return torch.stack([s(6)*(x*x-y*y),s(6)*2*x*y,s(8)*(3*r2-2)*y,s(8)*(3*r2-2)*x,s(8)*(3*x*x*y-y**3),s(8)*(x**3-3*x*y*y),s(5)*(6*r2*r2-6*r2+1),
        s(10)*(4*r2-3)*(x*x-y*y),s(10)*(4*r2-3)*2*x*y,s(10)*(x**4-6*x*x*y*y+y**4),s(10)*4*(x**3*y-x*y**3),s(7)*(20*r2**3-30*r2*r2+12*r2-1)])
def cubic(f):                                                   # Catmull-Rom's own transfer
    f=f.abs().clamp_min(1e-6); s=torch.sin(PI*f)/(PI*f); s2=torch.sin(2*PI*f)/(2*PI*f); return 3*s**2/(PI*f)**2*(s**2-s2)-(2/(PI*f)**2)*s2*(3*s2**2-1*0-2*s2**2-torch.cos(2*PI*f)) if 0 else None
_x=torch.linspace(-2,2,4001,dtype=torch.float64); _a=_x.abs(); _k=torch.where(_a<1,1.5*_a**3-2.5*_a**2+1,torch.where(_a<2,-.5*_a**3+2.5*_a**2-4*_a+2,torch.zeros_like(_a)))
def cr1(f): return (torch.cos(2*PI*f.double()[:,None]*_x[None])*_k[None]).sum(1).float()*float(_x[1]-_x[0])
def system(gather=True):
    s=torch.sinc(f1); G=torch.outer(s,s)
    if gather: g=cr1(f1).clamp_min(0); G=G*torch.outer(g,g)
    return G
def psf(fc,c,W,star,js,wl=1.,sysT=None,pupil=None,band=((.93,.25,.0),(1.,.5,0.),(1.07,.25,0.))):
    """the colour channel is a band, not a line: three wavelengths"""
    return sum(w*psf1(fc/b,c,W,star,js,wl*b,sysT,pupil) for b,w,_ in band)
def psf1(fc,c,W,star,js,wl=1.,sysT=None,pupil=None):
    """fc cutoff of this colour in cycles a pixel, W 12 numbers in waves of green, wl this colour's wavelength over green's.
    star: dict of [S] or [S,.]: xy(2) f(1) as(2) am(5) size(1). returns [S, planes, 64, 64], unit sum, centred on pixel 32"""
    ux,uy=FX/(fc/2),FY/(fc/2); rho=torch.sqrt(ux*ux+uy*uy+1e-12); edge=torch.sigmoid((1-rho)*(fc/2)/(f1[1]*.45)); m=rho<1.35
    Z=zern(ux,uy); q=(ux*ux+uy*uy)
    lens=(W[...,None,None]*Z).sum(-3)          # W [12] or [S,12]
    if pupil is not None: edge=edge*torch.exp(pupil[0]*q+pupil[1]*q*q)
    s=star; e=lambda v:v[:,None,None]
    la=e(s['am'][:,0])*ux+e(s['am'][:,1])*uy+e(s['am'][:,2])*(ux*ux-uy*uy)+e(s['am'][:,3])*2*ux*uy+e(s['am'][:,4])*q
    A=edge*torch.exp(torch.where(m,la,torch.zeros_like(la)).clamp(-6,6))
    ph=(lens if lens.dim()==3 else lens[None])+e(s['as'][:,0])*Z[0]+e(s['as'][:,1])*Z[1]                                     # waves of green
    foc=(c*(js[None,:]-s['f'][:,None]))[:,:,None,None]*q
    tot=2*PI*((ph[:,None]+foc)/wl)-2*PI*(e(s['xy'][:,0])*FX+e(s['xy'][:,1])*FY)[:,None]
    a=torch.fft.ifft2(torch.polar(A[:,None].expand_as(tot).contiguous(),torch.where(m,tot,torch.zeros_like(tot))))
    I=a.real**2+a.imag**2
    O=torch.fft.fft2(I); O=O/O[...,:1,:1].real
    T=(sysT if sysT is not None else SYS)*torch.exp(-2*PI*PI*(FX*FX+FY*FY)*(s['size'][:,None,None]**2))[:,None]
    I=torch.fft.ifft2(O*T).real
    I=torch.roll(I,(M//2,M//2),(-2,-1))[...,::2,::2]
    return I/4*4
SYS=system()
def solve(I,D,wt,B):
    """one brightness and a sloping ground for each plane: weighted least squares. I model, D data, wt weights [S,K,h,w]"""
    S,K,h,w=D.shape; I=I/I.detach().amax((-1,-2),keepdim=True); X=torch.cat([I.reshape(S,K,1,-1),B.expand(S,K,-1,-1)],2); Xw=X*wt.reshape(S,K,1,-1)
    G=Xw@X.transpose(-1,-2); r=(Xw*D.reshape(S,K,1,-1)).sum(-1,keepdim=True); d=torch.diagonal(G,dim1=-2,dim2=-1).mean(-1)[...,None,None]
    p=torch.linalg.solve(G+1e-7*d*torch.eye(G.shape[-1]),r); return (X*p).sum(2).reshape(S,K,h,w),p[...,0]
