"""python allfit.py --gpu : every lens fit in one turn of the lock: both captures, three colours, six groups; the made lens and the made perfect lens, blind"""
import sys; from lockit import *
from fit import *
keep=lambda q,*a:{k:q[k] for k in a if k in q}; ST=('xy','f','as','am','size'); lm=[0,0]+[1]*10
def whole(P,field,js,fc0,c0,wl,it=70,start=None):
    kw=dict(lensmask=lm,verbose=0,wl=wl)
    if start is None:
        q=fit(P,js,fc0,c0,iters=30,hold=('fc','W','pup','size','am','cf'),**kw)[0]
        start=keep(fit(P,js,fc0,c0,iters=30,hold=('fc','pup','cf'),star0=keep(q,'c',*ST),**kw)[0],'c','W',*ST)
    return fit(P,js,fc0,c0,iters=it,star0=start,field=field,hold=('pup',),**kw)
def line(tag,q,fc0,c0,per): print(tag,'S %.3f'%strehl(q['W']),'fc %.4f c %.4f'%(q['fc']*fc0,q['c']*c0),'W',np.round(q['W'].numpy()[2:],3).tolist(),'cf',q['cf'].numpy().round(4).tolist(),'loss %.1f'%np.median(per),flush=True)
def job(tag,P,js,field,fc0,c0,wl,G=6):
    t=time.time(); R={}; q,per,chi,F,D,b=whole(P,field,js,fc0,c0,wl); R['all']=(q,per,chi); line(tag+' all',q,fc0,c0,per)
    for g in range(G):
        i=np.arange(g,len(P),G); r=whole(P[i],field[i],js,fc0,c0,wl)[:3]; R[g]=r; line(f'{tag} {g}',r[0],fc0,c0,r[1])
    torch.save(dict(R=R,field=field,fc0=fc0,c0=c0),f'../m/gpu-{tag}.pt'); np.savez(f'../m/gpu-{tag}-fit.npz',F=F,D=D,js=js); print('  s',round(time.time()-t),flush=True)
t=lock() if DEV=='cuda' else None
try:
    for n in sys.argv[1].split(','):
        if n.startswith('made'):
            d=np.load(f'../m/{n}.npz',allow_pickle=True); P=d['P'][:,::2]; js=np.arange(-10,11)[::2]; job(n,P,js,np.zeros((len(P),2),np.float32),.53,.27,1.,G=4); continue
        fc0,c0,S,st=dict(beetle=(.532,.267,60,2),scarab=(.78,.19,60,2))[n]; d=np.load(f'../m/{n}-stars.npz'); N=int(d['N']); o=d['o'][:S]; h,w=np.load(f'../m/{n}-top.npy',mmap_mode='r').shape
        field=np.stack([(o[:,1]-h/2)/1000,(o[:,0]-w/2)/1000],1); js=np.arange(-N,N+1)[N%st::st] if (N%st) else np.arange(-N,N+1)[::st]
        for ci,(c,wl) in enumerate((('g',1.),('b',465/535),('r',600/535))): job(f'{n}-{c}',d['P'][:S,ci][:,js+N],js,field,fc0,c0,wl)
finally:
    if t: unlock(t)
