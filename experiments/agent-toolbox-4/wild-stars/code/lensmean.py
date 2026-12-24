import torch, numpy as np
def mean(tag):
    L=torch.load(f'../m/gpu-{tag}.pt',weights_only=False); R=L['R']; g=[k for k in R if k!='all']; W=np.array([R[k][0]['W'].numpy() for k in g]); fc=np.array([float(R[k][0]['fc'])*L['fc0'] for k in g]); c=np.array([float(R[k][0]['c'])*L['c0'] for k in g]); cf=np.array([R[k][0]['cf'].numpy() for k in g]); return W,fc,c,cf,R,L
def zmap(W,n=401):
    from lens import zern
    x=torch.linspace(-1,1,n); y,x=torch.meshgrid(x,x,indexing='ij'); Z=zern(x,y).numpy(); m=(x*x+y*y).numpy()<=1; w=np.tensordot(W,Z,1); return np.where(m,w,np.nan),m
def S(W): w,m=zmap(W,201); return abs(np.exp(2j*np.pi*w[m]).mean())**2
