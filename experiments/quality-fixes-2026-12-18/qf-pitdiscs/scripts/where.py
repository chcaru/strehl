"""Over the whole disc: mean light by size, merged against the sharp plane, and which planes weigh at each size, by thirds of the disc."""
import sys, numpy as np, torch, replay as r, cure as c
w=r.window(); G=r.G; L=torch.load(G/'out/levels-rule.pt'); F=torch.load(G/f'out/levels-{sys.argv[1]}.pt'); S=None
want={'P1':84,'P2':95}; Pl={}
for num,p,*_ in r.frames(w):
    if num in want.values(): Pl[num]=r.lap(r.lift(p))[0]
def band(L,k):
    M=[torch.zeros(1,*l.shape[1:]) for l in L]; M[k]=L[k][4:5]; return np.rot90(r.collapse(M)[0].numpy(),1)
W=r.weights(True); shares=[c.coarse_share(W,k) for k in range(3,8)]
for p in want:
    z=np.load(G/f'out/disc-{p}.npz'); b=z['box']; m=z['m']; x0,y0=(b[0]-3072)//2,(b[1]-2560)//2; s=np.s_[y0:y0+(m.shape[0]+1)//2,x0:x0+(m.shape[1]+1)//2]; mm=m[::2,::2]; full=np.zeros((1296,1296),bool); full[y0:y0+mm.shape[0],x0:x0+mm.shape[1]]=mm
    ii=np.argwhere(full); cutq=np.quantile(ii[:,0],[1/3,2/3])
    for t,(a,e) in enumerate(((0,cutq[0]),(cutq[0],cutq[1]),(cutq[1],9999))):
        q=full.copy(); q[:int(a)]=False; q[int(min(e,1296)):]=False
        sh=[band(Pl[want[p]],k)[q].mean() for k in range(8)]; me=[band(L,k)[q].mean() for k in range(8)]; fx=[band(F,k)[q].mean() for k in range(len(F))]
        print(p,'third',t,'sharp',' '.join('%6.0f'%v for v in sh),'|',round(sum(sh))); print('        rule ',' '.join('%6.0f'%v for v in me),'|',round(sum(me))); print('        fixed',' '.join('%6.0f'%v for v in fx),'|',round(sum(fx)+sum(me[len(F):])))
        cy,cx=np.argwhere(q).mean(0)
        for k in range(3,8):
            a_=np.rot90(shares[k-3].numpy(),1,(1,2)); v=a_[:,min(int(round(cy/2**k)),a_.shape[1]-1),min(int(round(cx/2**k)),a_.shape[2]-1)]; o=v.argsort()[::-1][:6]; print('          %3d px '%(2<<k),' '.join('%d:%.2f'%(w.numbers[i],v[i]) for i in o))
