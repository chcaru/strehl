"""The matrix from a kept plane's light to the master's, by round 3's fit (colour.py), from 40 single shots of the subject's glint list and their planes."""
from lib4 import *
def matrix(n='dragonfly'):
    f=R4/('matrix-%s.npy'%n)
    if f.exists(): return np.load(f),
    h=head(n); w_,h_=h['rect'][2:]; N=w_*h_; x0,y0,fw,fh=frame(n); P,C,_=glints(n); by={fr['plane']:fr for fr in h['frames']}; a,b=[],[]; g_=open(B/'store3'/n/'planes.bin','rb'); keep={}
    def block(q):
        g_.seek(q[0]); l=q[1]
        if l>N: return np.frombuffer(g_.read(4*N),'<f4').reshape(h_,w_)
        p=np.frombuffer(g_.read(2*N),'<u2').astype('f4'); at=np.frombuffer(g_.read(4*l),'<u4'); p[at]=np.frombuffer(g_.read(4*l),'<f4'); return p.reshape(h_,w_)
    for k in np.random.default_rng(5).permutation(len(P)):
        x,y,p=map(int,P[k]); X,Y=x-48-x0,y-47-y0
        if len(a)>=40: break
        if min(X,Y)<2 or X+98>fw or Y+98>fh or (len(keep)>=12 and p not in keep): continue
        if p not in keep: r=[block(q) for q in by[p]['blocks'][:4]]; keep[p]=np.rot90(np.stack([r[0],.5*(r[1]+r[2]),r[3]],-1)).copy()
        ox,oy=X%2,Y%2; s=C[k][oy:oy+94,ox:ox+94].reshape(47,2,47,2,3).mean((1,3)); a.append(keep[p][(Y+oy)//2:(Y+oy)//2+47,(X+ox)//2:(X+ox)//2+47].reshape(-1,3)); b.append(s.reshape(-1,3))
    a=np.concatenate(a).astype('f8'); b=np.concatenate(b).astype('f8'); w=1/(a.sum(1)+300)
    for _ in range(8): M=np.linalg.lstsq(a*w[:,None],b*w[:,None],rcond=None)[0]; e=np.abs(b-a@M).sum(1)/(a.sum(1)+300); w=1/(a.sum(1)+300)/(1+(e/np.median(e))**2)
    np.save(f,M); print(n,'matrix x 1e5',np.round(M*1e5,2).tolist(),'typical error %.3f'%np.median(np.abs(b-a@M).sum(1)/np.abs(b).sum(1)),flush=True); return M,
if __name__=='__main__': [matrix(n) for n in ('dragonfly','scarab','beetle')]
