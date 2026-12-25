"""Who would win the fine sizes if a plane were ranked by contrast (detail over its own light) instead of detail over noise?"""
import numpy as np, torch, replay as r
w=r.window(); x0,y0=w.where(0,0); P={'P1a':(4950,3580),'P1b':(4945,3560),'P1c':(4960,3565),'P2':(4587,3810),'P2b':(4590,3798)}
R={p:[[] for _ in range(4)] for p in P}
for num,p,luma,var,beta in r.frames(w):
    out,_,_,vv,g=r.evidence(luma,var,beta)
    for n,(x,y) in P.items():
        for k in range(4):
            sq=np.rot90(out[k][1].numpy(),1); gg=np.rot90(g[k][0].numpy(),1); fl=np.rot90(out[k][5].numpy(),1)*beta[k]
            i,j=((y-y0)//2)>>k,((x-x0)//2)>>k; R[n][k].append((sq[i,j],gg[i,j],fl[i,j]))
for n in P:
    for k in range(4):
        a=np.array(R[n][k]); e,l,f=a.T; ex=np.maximum(e-2*f,0); snr=ex/f; con=ex/l**2
        f1=lambda v:' '.join('%d:%.2f'%(w.numbers[q],(v[q]/v.max())) for q in v.argsort()[::-1][:6])
        print(n,'%2d px'%(2<<k),'by noise |',f1(snr),'| by contrast |',f1(con),'| contrast of the best two ways: %.3f %.3f'%(np.sqrt(con[snr.argmax()]),np.sqrt(con.max())))
