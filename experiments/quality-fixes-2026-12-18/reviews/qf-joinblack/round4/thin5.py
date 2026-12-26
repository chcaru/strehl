"""B. Thin lit and thin dark things that an arm loses, held against the kept planes. Fixed before any result was seen:
In green, square root, the second derivative across a line (Hessian at 1.2 px, the other direction under 0.4 of it), lit and dark apart. The reference at each px is the strongest of all kept planes, its direction and its plane. An arm keeps the thing if its own second derivative across that direction is there; the share is taken over 5 px along nothing, by a 5 px mean. Gain between a plane and a finished picture: the middle of the share over the px that today keeps.
LOST by arm B against base A: A keeps 0.6 or more and B under 0.3, the thing stronger than nine tenths of the window, parts joined over 2 px, 12 px or more long and 24 px or more in area, 150 px or more from a cut side. WON: the same with A and B changed over.
Must fail: twelve lines of today are wiped out by a blur of 3 px in discs of 12 px: they must be found.
    python -B thin.py <subject>"""
from lib5 import *
n=sys.argv[1]; h=head(n); w_,h_=h['rect'][2:]; N=w_*h_; x0,y0,W_,H_=frame(n); E=150
G=lambda a,o:nd.gaussian_filter(a,1.2,order=o)
def hess(g): r=np.sqrt(np.maximum(g,0)+2e-4).astype('f4'); return G(r,(0,2)),G(r,(2,0)),G(r,(1,1))
f=R5/('thin-%s.npz'%n)
if not f.exists():
    S=np.zeros((2,H_,W_),'f4'); T=np.zeros((2,H_,W_),'f2'); Q=np.zeros((2,H_,W_),'i2'); F=open(B/'store3'/n/'planes.bin','rb')
    for fr in h['frames']:
        g=np.empty((2*h_,2*w_),'f4')
        for (dx,dy,c),(at,l,_) in zip(h['sites'],fr['blocks']):
            if c!=1: continue
            F.seek(at)
            if l>N: v=np.frombuffer(F.read(4*N),'<f4')
            else: v=np.frombuffer(F.read(2*N),'<u2').astype('f4'); k=np.frombuffer(F.read(4*l),'<u4'); v[k]=np.frombuffer(F.read(4*l),'<f4')
            g[dy::2,dx::2]=v.reshape(h_,w_)
        a,b,c=hess(np.rot90(g)/14848); m=.5*(a+b); d=np.sqrt((.5*(a-b))**2+c*c); th=.5*np.arctan2(2*c,a-b)   # th: direction of the larger eigenvalue
        for i,(s,o,t) in enumerate(((-(m-d),m+d,th+np.pi/2),(m+d,m-d,th))):                                 # lit: most negative; dark: most positive
            s=np.where(np.abs(o)<.4*np.abs(s),s,0); s=cv2.blur(s,(3,3)); k=s>S[i]; S[i][k]=s[k]; T[i][k]=t[k]; Q[i][k]=fr['plane']
    np.savez(f,S=S,T=T,Q=Q)
z=np.load(f); S,T,Q=z['S'],z['T'].astype('f4'),z['Q']; e=np.zeros((H_,W_),bool); e[E:-E,E:-E]=True
def share(g):
    a,b,c=hess(g); out=[]
    for i,sign in enumerate((-1,1)): co,si=np.cos(T[i]),np.sin(T[i]); r=sign*(a*co*co+b*si*si+2*c*co*si); out.append(cv2.blur(r,(5,5))/np.maximum(cv2.blur(S[i],(5,5)),1e-6))
    return np.stack(out)
AR=ARMS; V={a:np.ascontiguousarray(arm(n,a)[...,1]).astype('f4') for a in AR}; K={a:share(v) for a,v in V.items()}; top=[np.percentile(S[i][e],90) for i in (0,1)]
strong=np.stack([(S[i]>top[i])&e for i in (0,1)]); gain=[np.median(K['today'][i][strong[i]&(K['today'][i]>.3)]) for i in (0,1)]; print(n,'gain lit %.2f dark %.2f'%tuple(gain))
for a in K: K[a]/=np.array(gain)[:,None,None]
def spots(A,B_):
    out=[]
    for i,word in enumerate(('lit','dark')):
        bad=strong[i]&(A[i]>=.6)&(B_[i]<.3); lab,m=nd.label(nd.binary_closing(bad,iterations=2))
        for k,sl in enumerate(nd.find_objects(lab),1):
            q=(lab[sl]==k)&bad[sl]; long=np.hypot(*[s.stop-s.start for s in sl])
            if long<12 or q.sum()<24: continue
            yy,xx=np.nonzero(q); j=len(xx)//2; s=S[i][sl]; loss=float((s*(A[i][sl]-B_[i][sl]))[q].sum()); y,x=int(np.median(yy))+sl[0].start,int(np.median(xx))+sl[1].start
            out.append((loss,x+x0,y+y0,word,int(q.sum()),int(long),int(np.median(Q[i][sl][q]))))
    return sorted(out,reverse=True)
rng=np.random.default_rng(6); made=V['today'].copy(); soft=nd.gaussian_filter(V['today'],3); at=[]
yy,xx=np.nonzero(strong[0]&(K['today'][0]>.9)); 
for k in rng.permutation(len(xx)):
    x,y=int(xx[k]),int(yy[k])
    if len(at)<12 and all(np.hypot(x-a,y-b)>80 for a,b in at) and (strong[0]&(K['today'][0]>.8))[y-8:y+9,x-8:x+9].sum()>50: at.append((x,y)); r=np.hypot(*np.ogrid[-12:13,-12:13])<=12; made[y-12:y+13,x-12:x+13][r]=soft[y-12:y+13,x-12:x+13][r]
kk=share(made)/np.array(gain)[:,None,None]; s=spots(K['today'],kk); print(n,'must fail: %d of %d made losses found, %d spots in all'%(sum(any(np.hypot(p[1]-x0-a,p[2]-y0-b)<16 for p in s) for a,b in at),len(at),len(s)))
res={}
PAIRS=(('today','rule'),('today','bounded'),('rule','bounded'),('today','bounded, no layer'),('rule, no layer','bounded, no layer'),('today, no layer','bounded, no layer'),('today','room'))
if os.environ.get('R5FIN'): PAIRS=(('today','roomy'),('rule','roomy'),('bounded','roomy'),('today','roomy, no layer'),('rule, no layer','roomy, no layer'),('bounded, no layer','roomy, no layer'))
for A_,B_ in PAIRS:
    lost,won=spots(K[A_],K[B_]),spots(K[B_],K[A_]); res[A_+' > '+B_]=lost,won; print('%s: against %s, %s LOSES %d (lit %d, dark %d; %d px), WINS %d (lit %d, dark %d; %d px)'%(n,A_,B_,len(lost),*[sum(p[3]==w for p in lost) for w in('lit','dark')],sum(p[4] for p in lost),len(won),*[sum(p[3]==w for p in won) for w in('lit','dark')],sum(p[4] for p in won)))
    print('   lost:',' | '.join('%d,%d %s %d px, plane %d, side %d'%(p[1],p[2],p[3],p[4],p[6],cut_edge(n,p[1],p[2])) for p in lost[:16]))
json.dump(res,open('thin-%s%s.json'%(n,'-roomy' if os.environ.get('R5FIN') else ''),'w')); 
