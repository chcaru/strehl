"""python small.py : three small reckonings. (1) what one plane of defocus takes off the next-plane cross spectrum at each aperture; (2) Strehl ratios of W1's colours at their own wavelength; (3) the group of butterfly glints that fell to .22, started again from its neighbours' lens"""
from phase import *; from chain import *; from lens import psf; import torch
B=[(.05,.1),(.1,.15),(.15,.2),(.2,.25),(.25,.3),(.3,.35),(.35,.4)]; g=np.fft.fftfreq(64); r=np.hypot(g[:,None],g[None])
for nm,k,c in (('f/5.6',1.,.2),('f/8',.7,.098)):
    W=torch.zeros(12); W[2],W[6],W[11]=-.105*k**3,.035*k**4,.016*k**6; s=dict(xy=torch.zeros(1,2),f=torch.zeros(1),am=torch.zeros(1,5),size=torch.tensor([.01])); s['as']=torch.zeros(1,2); js=torch.linspace(-3,3,61); H=np.fft.fft2(psf(.78*k,c,W,s,js)[0].numpy()); m=(r>.1)&(r<.25); b=(abs(H)**2*m).sum((1,2)).argmax(); print(nm,'kept by the next-plane cross spectrum, power',[round(float((H[b]*np.conj(H[b+10])).real[(r>=x)&(r<y)].sum()/(abs(H[b])**2)[(r>=x)&(r<y)].sum()),2) for x,y in B])
D='G:/strehl-work/tb4-wild-stars/m/'
for n in ('scarab','beetle'):
    for c,wl in (('r',600/535),('g',1.),('b',465/535)):
        R=torch.load(D+f'gpu-{n}-{c}.pt',weights_only=False); v=[R['R'][k][0]['W'] for k in range(6)]; print(n,c,'as W1 prints it',np.round(np.median([strehl(w) for w in v]),3),'at its own wavelength',np.round(np.median([strehl(w/wl) for w in v]),3),'coma y nm',np.round(np.median([float(w[2]) for w in v])*535,1),'spread',np.round(np.std([float(w[2]) for w in v])*535,1),'iris over green (1/wavelength expected %.2f)'%(1/wl),np.round(np.median([float(R['R'][k][0]['fc']) for k in range(6)])/wl/np.median([float(torch.load(D+f'gpu-{n}-g.pt',weights_only=False)['R'][k][0]['fc']) for k in range(6)]),2))
