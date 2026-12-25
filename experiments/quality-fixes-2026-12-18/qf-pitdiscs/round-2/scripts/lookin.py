import sys, numpy as np, torch, replay as r, cure as c, light as l
T=torch.from_numpy; G=r.G; w=r.window(); weigh=r.weights(True); X0,Y0=w.where(0,0)
S={k:c.coarse_share(weigh,k).numpy() for k in (0,1,2,3,4,5)}; gs={k:r.store(f'g{k}',None,'r') for k in range(1,7)}; E={k:r.store(f'e{k}',None,'r') for k in (2,3,4,5)}
L0=torch.load(G/'out/levels-rule.pt')
def lying(x,y): # upright px -> lying half-grid row, col
    i,j=(y-Y0)//2,(x-X0)//2; W=L0[0].shape[2]; return j, None, i
def at(a,x,y,k):  # a [n,h,w] lying
    u=np.rot90(np.asarray(a),1,(1,2)); i,j=min((y-Y0)//2>>k,u.shape[1]-1),min((x-X0)//2>>k,u.shape[2]-1); return u[:,i,j]
for a in sys.argv[1:]:
    x,y=map(int,a.split(',')); print('==',x,y)
    for k in (0,1,2):
        R=l.picture_of(L0,k+1)[None,0].numpy(); s=at(S[k],x,y,k); g=at(gs[k+1],x,y,k+1); o=s.argsort()[::-1][:7]
        print(' %d px: picture so far %.0f |'%(2<<k,at(R,x,y,k+1)[0]),' '.join('%d:%.2f(%.0f)'%(w.numbers[q],s[q],g[q]) for q in o))
    for k in (3,4,5):
        s=at(S[k],x,y,k); o=s.argsort()[::-1][:6]; print(' %d px:'%(2<<k),' '.join('%d:%.2f'%(w.numbers[q],s[q]) for q in o))
    for k in (2,4): e=at(E[k],x,y,k); o=e.argsort()[::-1][:10]; print(' held evidence at %d px:'%(2<<k),' '.join('%d:%.2f'%(w.numbers[q],e[q]/e.max()) for q in o))
