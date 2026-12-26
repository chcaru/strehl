"""Each kept plane by itself at a patch (native sites, half size), for what is truly there: every 8th plane, developed as the pictures are.   python -B strip.py <subject> <out.png> x,y ..."""
from lib3 import *
n,out,*L=sys.argv[1:]; L=[tuple(map(int,q.split(','))) for q in L]; h=head(n); w_,h_=h['rect'][2:]; N=w_*h_; x0,y0,fw,fh=frame(n); hf=20
f=open(B/'store3'/n/'planes.bin','rb'); cube=np.zeros((len(h['frames']),len(L),2*hf,2*hf,3),'f4')
def block(b):
    f.seek(b[0]); l=b[1]
    if l>N: return np.frombuffer(f.read(4*N),'<f4').reshape(h_,w_)
    p=np.frombuffer(f.read(2*N),'<u2').astype('f4'); at=np.frombuffer(f.read(4*l),'<u4'); p[at]=np.frombuffer(f.read(4*l),'<f4'); return p.reshape(h_,w_)
for i,fr in enumerate(h['frames']):
    a=[block(b) for b in fr['blocks'][:4]]; g=np.rot90(np.stack([a[0],.5*(a[1]+a[2]),a[3]],-1))
    for j,(x,y) in enumerate(L):
        cx,cy=(x-x0)//2,(y-y0)//2; p=g[max(cy-hf,0):cy+hf,max(cx-hf,0):cx+hf]; cube[i,j,:p.shape[0],:p.shape[1]]=p
np.savez(out[:-4]+'.npz',cube=cube,L=L,plane=[fr['plane'] for fr in h['frames']])
S=photograph(n); rows=[]; pick=range(0,len(h['frames']),8)
for j,(x,y) in enumerate(L):
    r=[cutout(seen(n,a,'as-developed'),n,x,y,2*hf,2) for a in ('today','rule','rule, no layer')]
    for i in pick:
        q=drawn(S,x-40,y-40,cube[i,j].repeat(2,0).repeat(2,1),(x-40,y-40,80,80),OWN[n])[::2,::2].repeat(4,0).repeat(4,1).copy(); cv2.putText(q,str(h['frames'][i]['plane']),(3,12),0,.4,(255,255,0),1); r.append(q)
    r[0]=r[0].copy(); cv2.putText(r[0],'%d,%d'%(x,y),(3,12),0,.4,(255,255,0),1); r=r+[np.zeros_like(r[0])]*(-len(r)%11)
    for k in range(0,len(r),11): rows.append(np.concatenate([np.pad(q,((0,4),(0,4),(0,0)),constant_values=128) for q in r[k:k+11]],1))
cv2.imwrite(out,np.concatenate(rows,0)[...,::-1]); print(len(rows))
