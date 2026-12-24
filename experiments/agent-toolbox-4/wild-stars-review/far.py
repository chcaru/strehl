"""python far.py : W1's scarab glints in its own groups of ten, each fitted from far starts it did not try. Does the ratio come back?"""
import sys; from chain import *
D='G:/strehl-work/tb4-wild-stars/m/'; d=np.load(D+'scarab-stars.npz'); js=np.arange(-15,16)[1::2]; P=d['P'][:60,0][:,1::2]; W0=torch.load(D+'gpu-scarab-g.pt',weights_only=False); f=lambda p:float((np.log1p(p/3)*3).mean())
def lensw(**k): W=torch.zeros(12); [W.__setitem__(NAMES.index(a),v) for a,v in k.items()]; return W
START={'coma the other way':(lensw(comaY=.12),1.),'much spherical':(lensw(comaY=-.14,sph=.14,sph2=.044),1.3),'spherical the other way':(lensw(sph=-.12),1.),'coma across':(lensw(comaX=.12),1.)}
for g in (0,1):
    i=np.arange(g,60,6); print('group',g,'W1: S %.3f robust loss %.2f'%(strehl(W0['R'][g][0]['W']),f(W0['R'][g][1])),flush=True)
    for nm,(W,c) in START.items():
        q=fit(P[i],js,.78,.19,iters=30,hold=('fc','pup','cf','W'),star0=dict(W=W.clone(),c=torch.tensor(c)),lensmask=LM,verbose=0)[0]; q,per,chi=fit(P[i],js,.78,.19,iters=100,hold=('pup','cf'),star0=keep(q,'c','W',*ST),lensmask=LM,verbose=0)[:3]
        print('   from %-24s S %.3f coma y %+.3f x %+.3f sph %+.3f %+.3f loss %.2f'%(nm,strehl(q['W']),q['W'][2],q['W'][3],q['W'][6],q['W'][11],f(per)),flush=True)
