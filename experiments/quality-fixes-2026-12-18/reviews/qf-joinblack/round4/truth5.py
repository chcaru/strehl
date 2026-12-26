"""4. The veils. Every patch of 25 px or more where an arm's colour lies over 25 of 255 off today's, or off round 3's, judged by the plane with the most fine detail round it (round 3's truth.py: its search, its smoothing of 2 px, its thresholds, unchanged). ADDED: the arm lighter than that plane by over 25 over the patch, today by 12 or less. TAKEN AWAY: the other way about. BACK: today over 25, round 3 by 12 or less, the arm over 12.
Must fail: the same search run on a copy of today with ten soft bright patches laid into dark places finds how many of the ten as ADDED.
    python -B truth5.py <subject> <arm>"""
from lib5 import *
from matrix4 import matrix
from bench import develop
from collections import Counter
n,F_=sys.argv[1:3]; BASE='rule, no layer' if 'no layer' in F_ else 'rule'; S=photograph(n); h=head(n); w_,h_=h['rect'][2:]; N=w_*h_; x0,y0,fw,fh=frame(n); hf=20; f=open(B/'store3'/n/'planes.bin','rb')
M=matrix(n)[0]; full=lambda a:cv2.GaussianBlur(np.asarray(a,'f4'),(0,0),2); col=lambda a:full(a)-full(a).mean(2,keepdims=True)
AR=('today',BASE,F_); V={a:np.asarray(seen(n,a,'as-developed')) for a in AR}; r=np.random.default_rng(5); made=np.array(V['today']); at=[]; lumt=full(V['today']).mean(2)
yy,xx=np.nonzero((lumt<60)&(lumt>4))
for i in r.permutation(len(xx)):
    x,y=int(xx[i]),int(yy[i])
    if len(at)<10 and 60<x<fw-60 and 60<y<fh-60 and all(np.hypot(x-a,y-b)>150 for a,b in at): at.append((x,y)); g=np.exp(-(np.hypot(*np.ogrid[-20:21,-20:21])**2)/(2*8**2))[...,None]*np.array([130,10,60]); made[y-20:y+21,x-20:x+21]=np.clip(made[y-20:y+21,x-20:x+21]+g,0,255).astype('u1')
V['made']=made; AR=(*AR,'made'); d=np.zeros((fh,fw),'f4'); ct=col(V['today'])
for a in (F_,BASE,'made'): d=np.maximum(d,np.abs(col(V[a])-ct).max(2))
d=np.maximum(d,np.abs(col(V[F_])-col(V[BASE])).max(2)); lab,m=nd.label(d>25); ar=np.bincount(lab.ravel()); ids=[i for i in np.argsort(-ar[1:])+1 if ar[i]>=25]; ob=nd.find_objects(lab); L=[]
for i in ids: yy,xx=np.nonzero(lab[ob[i-1]]==i); L.append((min(max(int(np.median(xx))+ob[i-1][1].start,42),fw-42),min(max(int(np.median(yy))+ob[i-1][0].start,42),fh-42)))
cube=np.zeros((len(h['frames']),len(L),40,40,3),'f4')
def block(b):
    f.seek(b[0]); l=b[1]
    if l>N: return np.frombuffer(f.read(4*N),'<f4').reshape(h_,w_)
    p=np.frombuffer(f.read(2*N),'<u2').astype('f4'); q=np.frombuffer(f.read(4*l),'<u4'); p[q]=np.frombuffer(f.read(4*l),'<f4'); return p.reshape(h_,w_)
for i,fr in enumerate(h['frames']):
    a=[block(b) for b in fr['blocks'][:4]]; g=np.rot90(np.stack([a[0],.5*(a[1]+a[2]),a[3]],-1))
    for j,(x,y) in enumerate(L): cube[i,j]=g[y//2-hf:y//2+hf,x//2-hf:x//2+hf]
T={a:Counter() for a in AR}; out=[]
for j,(i,(x,y)) in enumerate(zip(ids,L)):
    x-=x%2; y-=y%2; q=lab[y-40:y+40,x-40:x+40]==i
    if q.sum()<10: continue                                                      # at the window's cut side: out of the box
    g=cube[:,j,...,1]; hp=np.stack([z-cv2.blur(z,(5,5)) for z in g])/np.sqrt(np.maximum(g,0)+50); near=nd.binary_dilation(q[::2,::2],iterations=8)
    e=np.array([np.percentile(np.abs(z[near]),90) for z in hp]); k=int(nd.gaussian_filter1d(e,1.5).argmax()); dev=drawn(S,x+x0-40,y+y0-40,(cube[k,j]@M).astype('f4').repeat(2,0).repeat(2,1),(x+x0-40,y+y0-40,80,80),lib3.OWN[n])
    t=full(dev); lt=float(np.median(t.mean(2)[q])); s=np.s_[y-40:y+40,x-40:x+40]; off={a:float(np.median(np.abs(full(V[a][s])-t).max(2)[q])) for a in AR}; over={a:float(np.median(full(V[a][s]).mean(2)[q]))-lt for a in AR}; tag=''
    for a in AR[1:]:
        T[a]['nearer' if off[a]<off['today']-8 else 'farther' if off[a]>off['today']+8 else 'alike']+=1
        if over[a]>25 and over['today']<=12: T[a]['ADDED']+=1; T[a]['ADDED px']+=int(ar[i]); tag+=' ADDED by '+a
        if over[a]<=12 and over['today']>25: T[a]['TAKEN']+=1; T[a]['TAKEN px']+=int(ar[i])
    if over['today']>25 and over[BASE]<=12 and over[F_]>12: T[F_]['BACK']+=1; tag+=' BACK'
    out.append(dict(x=x+x0,y=y+y0,px=int(ar[i]),plane=k,off=off,over=over,tag=tag,cut=cut_edge(n,x+x0,y+y0)))
    if tag and 'by made' not in tag or abs(off[F_]-off[BASE])>12: print('%d,%d %5d px plane %d side %d | off the sharp plane: today %.0f, %s %.0f, %s %.0f | lighter: %+.0f %+.0f %+.0f |%s'%(x+x0,y+y0,ar[i],k,out[-1]['cut'],off['today'],BASE,off[BASE],F_,off[F_],over['today'],over[BASE],over[F_],tag),flush=True)
hit=sum(any('by made' in o['tag'] and np.hypot(o['x']-x0-a,o['y']-y0-b)<25 for o in out) for a,b in at); print(n,len(L),'patches; made veils found as added: %d of %d'%(hit,len(at)))
for a in AR[1:-1]: print('  ',a,dict(T[a]))
json.dump(out,open('truth5-%s-%s.json'%(n,F_.replace(', ','-').replace(' ','-')),'w'))
