"""Q6. Every patch of 25 px or more whose colour the rule (no layer) changes by over 25 of 255 (patches.py), judged by the kept planes themselves: the truth is the plane with the most fine detail round the patch (green, less its 2 px mean, over the root of the light, 40 px box round the patch), developed as the pictures are. Which arm's smoothed picture lies nearer to it over the patch? Counted too: a veil ADDED (the arm lighter than the truth over the patch by over 25 of 255, today not) and a veil TAKEN AWAY (today lighter, the arm not).
Check of the method: on patches with a single sharp shot it must agree with the shot.
    python -B truth.py <subject>"""
from colour import *
from bench import develop
n=sys.argv[1]; S=photograph(n); h=head(n); w_,h_=h['rect'][2:]; N=w_*h_; x0,y0,fw,fh=frame(n); hf=20; f=open(B/'store3'/n/'planes.bin','rb')
M=matrix()[0]; full=lambda a:cv2.GaussianBlur(np.asarray(a,'f4'),(0,0),2); col=lambda a:full(a)-full(a).mean(2,keepdims=True)
AR=('today','today, no layer','rule','rule, no layer','round 2'); V={a:seen(n,a,'as-developed') for a in AR}
d=np.abs(col(V['rule, no layer'])-col(V['today'])).max(2); lab,m=nd.label(d>25); ar=np.bincount(lab.ravel()); ids=[i for i in np.argsort(-ar[1:])+1 if ar[i]>=25]; ob=nd.find_objects(lab); L=[]
for i in ids:
    yy,xx=np.nonzero(lab[ob[i-1]]==i); L.append((int(np.median(xx))+ob[i-1][1].start,int(np.median(yy))+ob[i-1][0].start))
L=[(min(max(x,42),fw-42),min(max(y,42),fh-42)) for x,y in L]
c=R/('truth-%s.npz'%n)
if not c.exists():
    cube=np.zeros((len(h['frames']),len(L),40,40,3),'f4')
    def block(b):
        f.seek(b[0]); l=b[1]
        if l>N: return np.frombuffer(f.read(4*N),'<f4').reshape(h_,w_)
        p=np.frombuffer(f.read(2*N),'<u2').astype('f4'); at=np.frombuffer(f.read(4*l),'<u4'); p[at]=np.frombuffer(f.read(4*l),'<f4'); return p.reshape(h_,w_)
    for i,fr in enumerate(h['frames']):
        a=[block(b) for b in fr['blocks'][:4]]; g=np.rot90(np.stack([a[0],.5*(a[1]+a[2]),a[3]],-1))
        for j,(x,y) in enumerate(L): cube[i,j]=g[y//2-hf:y//2+hf,x//2-hf:x//2+hf]
    np.savez(c,cube=cube)
cube=np.load(c)['cube']; P,C,_=glints(n); T={}; T2={}; agree=[]
from collections import Counter
veil=Counter(); px=Counter(); keep=[]
for j,(i,(x,y)) in enumerate(zip(ids,L)):
    x-=x%2; y-=y%2; q=lab[y-40:y+40,x-40:x+40]==i; g=cube[:,j,...,1]; hp=np.stack([z-cv2.blur(z,(5,5)) for z in g])/np.sqrt(np.maximum(cube[:,j,...,1],0)+50); near=nd.binary_dilation(q[::2,::2],iterations=8)
    e=np.array([np.percentile(np.abs(z[near]),90) for z in hp]); k=int(nd.gaussian_filter1d(e,1.5).argmax())
    dev=lambda i_: drawn(S,x+x0-40,y+y0-40,(cube[i_,j]@M).astype('f4').repeat(2,0).repeat(2,1),(x+x0-40,y+y0-40,80,80),OWN[n])
    t=full(dev(k)); lum=lambda a:float(np.median(full(a).mean(2)[q])); r={a:np.asarray(V[a][y-40:y+40,x-40:x+40]) for a in AR}; off={a:float(np.median(np.abs(full(r[a])-t).max(2)[q])) for a in AR}; lt=float(np.median(t.mean(2)[q])); over={a:lum(r[a])-lt for a in AR}
    v='nearer' if off['rule, no layer']<off['today']-8 else 'farther' if off['rule, no layer']>off['today']+8 else 'alike'
    T[v]=T.get(v,0)+1; px[v]+=int(ar[i])
    for a in AR[1:]:
        if over[a]>25 and over['today']<=12:
            if a=='rule, no layer': print('VEIL ADDED at %d,%d, %d px, %+.0f over the sharp plane, %d px from a cut side'%(x+x0,y+y0,ar[i],over[a],cut_edge(n,x+x0,y+y0)))
            veil[a,'added']+=1; veil[a,'added px']+=int(ar[i])
        if over[a]<=12 and over['today']>25: veil[a,'taken away']+=1; veil[a,'taken away px']+=int(ar[i])
    kk=np.hypot(P[:,0]-x-x0,P[:,1]-y-y0).argmin(); sh=''
    if np.hypot(P[kk,0]-x-x0,P[kk,1]-y-y0)<30:
        X,Y=int(P[kk,0])-48,int(P[kk,1])-47; im=full(drawn(S,X,Y,np.ascontiguousarray(C[kk]),(X,Y,96,96),OWN[n])); MM=(lab[max(Y-y0,0):Y-y0+96,max(X-x0,0):X-x0+96]==i); 
        if MM.shape==(96,96) and MM.sum()>=15:
            o=[float(np.median(np.abs(full(V[a][Y-y0:Y-y0+96,X-x0:X-x0+96])-im).max(2)[MM])) for a in ('today','rule, no layer')]; s='nearer' if o[1]<o[0]-8 else 'farther' if o[1]>o[0]+8 else 'alike'; agree.append((v,s)); sh='shot says '+s
    if j<45 or v=='farther': print('%d,%d %5d px, sharp plane %d, off it: today %.0f, rule %.0f, rule no layer %.0f, round 2 %.0f | lighter than it: today %+.0f, rule no layer %+.0f | %s %s'%(x+x0,y+y0,ar[i],k,off['today'],off['rule'],off['rule, no layer'],off['round 2'],over['today'],over['rule, no layer'],v,sh))
print(n,'patches',T,'px',dict(px)); print('veils',{' '.join(k):v for k,v in veil.items()}); print('planes against shots',Counter(agree))
