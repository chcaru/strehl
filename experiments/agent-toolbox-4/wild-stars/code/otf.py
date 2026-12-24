"""the measured lens as a transfer for each colour, at the merge's focus (half a plane either side), and the round ideal lens of the same iris"""
from lens import *
import lens
WLS={'r':600/535,'g':1.,'b':465/535}
def otf(q,col,n,m,fc0,c0,ideal=False,sys_blur=.45,js=(-.6,-.3,0,.3,.6),field=None):
    """complex transfer on an n x m FFT grid (cycles a pixel), and the PSF"""
    W=q['W'].clone()*0 if ideal else q['W'].clone()
    if field is not None and not ideal: W[2:4]+=q['cf']@torch.tensor(field,dtype=torch.float32)
    wl=WLS[col]; fc=float(q['fc'])*fc0/wl; c=float(q['c'])*c0
    s=dict(xy=torch.zeros(1,2),f=torch.zeros(1),am=torch.zeros(1,5),size=torch.tensor([sys_blur])); s['as']=torch.zeros(1,2)
    def P(j): return psf(fc,c,W,s,torch.tensor([float(v) for v in j]),wl=wl)[0]
    js0=torch.linspace(-1.5,1.5,31); z=P(js0).amax((-1,-2)); b=float(js0[z.argmax()])                            # best focus by the brightest peak
    p=P([b+j for j in js]).mean(0).numpy(); p=p/p.sum()
    yy,xx=np.mgrid[-32:32,-32:32]
    # place: the peak of the blurred spot stands on the pixel, so nothing moves
    import cv2; g=cv2.GaussianBlur(p,(0,0),.8); y,x=np.unravel_index(g.argmax(),g.shape); d=lambda a,b,c:(a-c)/2/(a-2*b+c); oy=y-32+d(g[y-1,x],g[y,x],g[y+1,x]); ox=x-32+d(g[y,x-1],g[y,x],g[y,x+1])
    a=np.zeros((n,m)); a[:64,:64]=p; H=np.fft.rfft2(a); fy=np.fft.fftfreq(n)[:,None]; fx=np.fft.rfftfreq(m)[None]; H*=np.exp(2j*np.pi*(fy*(32+oy)+fx*(32+ox))); return H,p,(b,oy,ox)
