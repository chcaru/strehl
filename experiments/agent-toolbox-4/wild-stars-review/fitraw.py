"""python fitraw.py NAME FC0 C0 [thirds] : W1's own fit on glints of the whole frame, green straight from the RAWs. The fraction of a pixel left in each plane is taken out by the same cubic the engine uses.
Glints are taken in groups of ten, in order of how lone and small they are; the worst third by the share explained is dropped once and the rest fitted again."""
from chain import *; import maker as mk
n,fc0,c0=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); G='G:/strehl-work/tb4-review-stars/'; z=np.load(G+f'm/raw-{n}.npz'); P,F,o,N=z['P'],z['F'],z['o'],int(z['N'])
def put(p,f):                                                        # the picture at y+fy, x+fx
    for ax,t in ((0,f[0]),(1,f[1])): p=sum(mk.cubic(np.array(q-t))*np.roll(p,-q,ax) for q in range(-1,3))
    return p.astype(np.float32)
Q=np.stack([[put(p,f) for p,f in zip(a,b)] for a,b in zip(P,F)])[:,:,2:-2,2:-2]; js=np.arange(-N,N+1); step=2 if N>9 else 1; pick=js[(N%step)::step]; field=np.stack([(o[:,1]-3168)/1000,(o[:,0]-4752)/1000],1)*0
def run(tag,i):
    q,per,chi=whole(Q[i][:,pick+N],field[i],pick,fc0,c0); report(f'{n} {tag} ({len(i)} glints)',q,per,chi,fc0,c0,G+f'm/fit-raw-{n}-{tag}.pt'); return q,per,chi
if __name__=='__main__':
    M=min(len(Q),int(sys.argv[4]) if len(sys.argv)>4 else 40); g=max(M//10,1); chi=np.zeros(M); per=np.zeros(M)
    for a in range(g): i=np.arange(a,M,g); q,p,c=run(f'g{a}',i); chi[i]=c; per[i]=p
    good=np.argsort(-chi)[:M*2//3]; good.sort(); g=max(len(good)//10,1); print('kept',len(good),'explained at least',chi[good].min().round(2))
    for a in range(g): run(f'best{a}',good[a::g])
    np.save(G+f'm/good-{n}.npy',good)
