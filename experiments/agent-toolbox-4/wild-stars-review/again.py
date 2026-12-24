"""python again.py : the ten butterfly glints that gave .22, fitted again from their neighbours' lens; and W1's groups from other starts. Is .22 a worse fit, or as good?"""
import sys; sys.argv=['x','bf56','.78','.22']; from fitraw import *
i=np.arange(0,40,4); K0=torch.load(G+'m/fit-raw-bf56-g1.pt',weights_only=False)['q']; bad=torch.load(G+'m/fit-raw-bf56-g0.pt',weights_only=False); st=dict(W=K0['W'].clone(),c=K0['c'].clone())
q,per,chi=fit(Q[i][:,pick+N],pick,fc0,c0,iters=30,hold=('fc','pup','cf','W'),star0=st,lensmask=LM,verbose=0)[:3]; q,per,chi=fit(Q[i][:,pick+N],pick,fc0,c0,iters=100,hold=('pup','cf'),star0=keep(q,'c','W',*ST),lensmask=LM,verbose=0)[:3]
f=lambda p:float((np.log1p(p/3)*3).mean()); report('g0 from the neighbours lens',q,per,chi,fc0,c0,G+'m/fit-raw-bf56-g0b.pt'); print('robust loss: from nothing %.2f, from the neighbours %.2f'%(f(bad['per']),f(per)))
