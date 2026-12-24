"""python fit.py NAME C0 FC0 NSTARS OUT [step k] : lens from the stars, green"""
import sys, time, json, torch
DEV="cuda" if "--gpu" in sys.argv else "cpu"
torch.set_default_device(DEV)
from lens import *
def fit(P,js,fc0,c0,iters=60,lensmask=None,W0=None,noise=(4.,.35),mis=.04,verbose=1,nlens=12,wl=1.,freeze=False,star0=None,hold=(),field=None):
    S,K,h,w=P.shape; D=torch.tensor(P,device=DEV); R=h//2; js=torch.tensor(js,dtype=torch.float32)
    yy,xx=torch.meshgrid(torch.arange(-R,R+1)/R,torch.arange(-R,R+1)/R,indexing='ij'); B=torch.stack([torch.ones(h*h),yy.reshape(-1),xx.reshape(-1)])[None,None]
    pkv=D.amax((-1,-2),keepdim=True); g=(D-D.amin((-1,-2),keepdim=True)); wt=1/(noise[0]+noise[1]*D.clamp_min(0)+(mis*pkv)**2)
    # discs: count only the star and a rim round it
    rad=torch.sqrt(yy**2+xx**2)*R; rr=(abs(c0)*4/fc0)*(js.abs())+7.5; wt=wt*torch.sigmoid((rr[:,None,None]-rad)/.8)[None]
    norm=(wt>0).sum()/S
    p=dict(fc=torch.tensor(1.),c=torch.tensor(1.),W=torch.zeros(12) if W0 is None else torch.tensor(W0,dtype=torch.float32).clone(),xy=torch.zeros(S,2),f=torch.zeros(S),am=torch.zeros(S,5),size=torch.full((S,),.45),jit=torch.zeros(K,2),pup=torch.zeros(2),cf=torch.zeros(2,2))
    fld=torch.zeros(S,2) if field is None else torch.tensor(field,dtype=torch.float32)      # thousands of pixels from the middle of the window, (y,x)
    p['as']=torch.zeros(S,2)
    if star0: p.update({k:v.clone().to(DEV) for k,v in star0.items()})
    q0=(D[:,K//2]-D[:,K//2].amin((-1,-2),keepdim=True)); 
    rob=torch.ones(S,1,1,1)
    names=[k for k in p if k not in ('jit',)+tuple(hold) and not(freeze and k in ('fc','c','W','pup','cf'))]
    for k in names: p[k].requires_grad_(True)
    scale=dict(fc=.05,c=.1,W=.05,xy=.5,f=.7,am=.4,size=.2,pup=.2); scale['as']=.1; scale['cf']=.05
    z={k:(p[k].detach()/scale[k]).requires_grad_(True) for k in names}
    def params(): return {**{k:v for k,v in p.items()},**{k:z[k]*scale[k] for k in names}}
    lm=torch.ones(12) if lensmask is None else torch.tensor(lensmask,dtype=torch.float32)
    def lensW(q): W=(q['W']*lm)[None].repeat(S,1); add=fld@q['cf'].T; return W+torch.nn.functional.pad(add,(2,8))      # coma y, coma x
    def model(q): return psf(q['fc']*fc0/wl,q['c']*c0,lensW(q),q,js,wl=wl,pupil=q['pup'])[...,32-R:33+R,32-R:33+R]
    def loss():
        q=params(); I=model(q); F,b=solve(I,D,wt,B); per=((F-D)**2*wt).sum((1,2,3))/norm*100
        reg=(q['am']**2).sum(1)*.01+(q['as']**2).sum(1)*.02
        return per,reg,F,b,q
    opt=torch.optim.LBFGS(list(z.values()),lr=1,max_iter=iters,history_size=20,line_search_fn='strong_wolfe',tolerance_change=1e-7)
    def clo(): opt.zero_grad(); per,reg,*_=loss(); l=(torch.log1p(per/3.)*3.+reg).mean(); l.backward(); return l
    t=time.time(); opt.step(clo)
    with torch.no_grad(): per,reg,F,b,q=loss(); bb=B[0,0]*wt.reshape(S,K,1,-1).sqrt(); dd=(D*wt.sqrt()).reshape(S,K,-1,1); cf=torch.linalg.solve(bb@bb.transpose(-1,-2),bb@dd); chi=1-((F-D)**2*wt).sum((1,2,3))/((dd[...,0]-(cf.transpose(-1,-2)@bb)[:,:,0])**2).sum((1,2))
    if verbose: print('t',round(time.time()-t),'loss',per.median().item(),'explained',np.percentile(chi.cpu().numpy(),[10,50,90]).round(3),'fc',round(q['fc'].item()*fc0/wl,4),'c',round(q['c'].item()*c0,4),'pup',q['pup'].cpu().numpy().round(2),flush=True); print({n:round(v,3) for n,v in zip(NAMES,q['W'].tolist())},flush=True)
    return {k:v.detach().cpu() for k,v in q.items()},per.cpu().numpy(),chi.cpu().numpy(),F.cpu().numpy(),D.cpu().numpy(),b.cpu().numpy()
def strehl(W,am=None,skip=()):
    W=W.to(DEV)
    x=torch.linspace(-1,1,201); y,x=torch.meshgrid(x,x,indexing='ij'); m=(x*x+y*y)<=1; Z=zern(x,y); w=sum(W[i]*Z[i] for i in range(12) if i not in skip); return float(torch.exp(2j*PI*w[m]).mean().abs()**2)
