"""1. Line B: the blind look. Three pictures of each place in a hidden order beside the kept plane that is sharpest there: today, round 3's rule (`on`), round 4's (`bounded`).
The rule for the places, written before any was drawn or looked at (seed 4126). For each subject 32, no place twice:
  12 from the places where round 3 and round 4 differ as shown; 8 from those where today and round 4 differ; 8 from all glints; 4 from anywhere that has light (green over 60 DN in the sharpest plane's middle).
  "Differ as shown": 20 of 255 as developed, or a quarter of the light where green is over 5,000 DN; 9 px joined; every such place counts once, large or small.
  None within 40 px of any place named in any record or review of the rule, of the guard or of the lost drawing, or judged in an earlier blind look. 100 px apart. 500 px or more inside (scarab 300: its window is small).
  Of each kind every second place shows the three arms with the glint layer; the others show today as it is, with the layer, against the two rules without it.
Checks: in each half three places a second time in another order, three where all three are today's and one is blurred by hand.
Sharpest: the plane with the most fine structure (1 to 4 px, green) in a disc of 14 px.
    python -B blind5.py draw | shots | sheets | tell <answers.json>"""
from lib5 import *
import re, glob
D=R5/'blind'; K=R5/'kept-apart'; HALF=36; TON=('as-developed','dark','bright'); r=np.random.default_rng(4126); SUB=('dragonfly','beetle','scarab')
TRIO={1:('today','rule','bounded'),0:('today','rule, no layer','bounded, no layer')}
def spent():
    E=W/'experiments/quality-fixes-2026-12-18'; out=set(); F=[*glob.glob(str(E/'qf-joinblack*')),*glob.glob(str(E/'qf-joinblack/**/*'),recursive=True),*glob.glob(str(E/'qf-glint*/**/*'),recursive=True),*glob.glob(str(E/'qf-glint*.md')),*glob.glob(str(E/'qf-lostdrawing*/**/*'),recursive=True),*glob.glob(str(E/'qf-lostdrawing*.md'))]
    for q in ('qf-joinblack','qf-glintrule','qf-glintlines','qf-lostdrawing'): F+=glob.glob(str(E/'reviews'/(q+'*')))+glob.glob(str(E/'reviews'/q/'**/*'),recursive=True)
    F+=['C:/strehl-scratch/impl/wt/qf-joinblack/experiments/quality-fixes-2026-12-18/qf-joinblack/round4/README.md','C:/strehl-scratch/impl/wt/qf-glintrule/experiments/quality-fixes-2026-12-18/qf-glintrule/README.md']
    for f in F:
        if 'round-4' not in f and 'qf-joinblack\\round4' not in f.split('reviews')[-1] and os.path.isfile(f) and f.endswith(('.md','.json','.py')) and os.path.getsize(f)<3e6:
            t=open(f,encoding='utf-8',errors='ignore').read()
            for a,b in re.findall(r'(?<!\d)([1-6]\d{3}),\s{0,12}([1-6]\d{3})(?!\d)',t): out.add((int(a),int(b)))
            for a,b in re.findall(r'"x":\s*(\d{4}),\s*"y":\s*(\d{4})',t): out.add((int(a),int(b)))
    for n in SUB:
        f=pathlib.Path('G:/strehl-work/qf-glintrule/fin')/n/'picks.json'
        if f.exists():
            for v in json.loads(f.read_text()).values(): out|={(p[0],p[1]) for p in v}
    return np.array(sorted(out))
def spots(n,a,b,edge):
    d=np.abs(np.asarray(seen(n,a,'as-developed')).astype('i2')-seen(n,b,'as-developed')).max(2)>=20; g,h=(np.ascontiguousarray(arm(n,q)[...,1]).astype('f4')*14848 for q in (a,b)); d|=(np.maximum(g,h)>5000)&(np.abs(g-h)>.25*np.maximum(g,h)); d[:edge]=d[-edge:]=d[:,:edge]=d[:,-edge:]=False
    lab,k=nd.label(d,np.ones((3,3))); ok=np.bincount(lab.ravel(),minlength=k+1)>=9; ok[0]=False; lab,k=nd.label(nd.binary_dilation(ok[lab],np.ones((3,3)),iterations=4)); x0,y0,*_=frame(n)
    return [(int(p[1])+x0,int(p[0])+y0) for p in nd.maximum_position(cv2.blur(d.astype('f4'),(9,9)),lab,range(1,k+1))]
def planes(n):
    h=head(n); w_,h_=h['rect'][2:]; N=w_*h_
    with open(B/'store3'/n/'planes.bin','rb') as f:
        for fr in h['frames']:
            o=np.zeros((2*h_,2*w_,3),'f4')
            for (dx,dy,c),q in zip(h['sites'],fr['blocks']):
                f.seek(q[0]); l=q[1]
                if l>N: b=np.frombuffer(f.read(4*N),'<f4')
                else: b=np.frombuffer(f.read(2*N),'<u2').astype('f4'); i=np.frombuffer(f.read(4*l),'<u4'); b[i]=np.frombuffer(f.read(4*l),'<f4')
                o[dy::2,dx::2,c]=b.reshape(h_,w_)
            yield fr['plane'],np.rot90(o)
if __name__=='__main__':
    what=sys.argv[1]
    if what=='draw':
        S=spent(); print(len(S),'places are spent, whatever their subject'); key=[]
        for n in SUB:
            edge=300 if n=='scarab' else 500; got=[]; x0,y0,w,h=frame(n)
            def draw(pool,k,kind):
                all_=len(pool); pool=[p for p in pool if cut_edge(n,*p[:2])>=edge and np.hypot(S[:,0]-p[0],S[:,1]-p[1]).min()>40]; c=0
                for i in r.permutation(len(pool)):
                    p=pool[i]
                    if c<k and all(np.hypot(p[0]-q[0],p[1]-q[1])>=100 for q in got): got.append((int(p[0]),int(p[1]),kind,(c+1)%2)); c+=1
                print(n,kind,all_,'places,',len(pool),'unspent and inside,',c,'drawn',flush=True)
            draw(spots(n,'rule','bounded',edge)+spots(n,'rule, no layer','bounded, no layer',edge),12,'3 against 4'); draw(spots(n,'today','bounded',edge),8,'today against 4'); draw([tuple(p[:2]) for p in glints(n)[0]],8,'glint')
            v=np.ascontiguousarray(arm(n,'bounded')[...,1]); a=[(int(x)+x0,int(y)+y0) for x,y in zip(r.integers(edge,w-edge,400),r.integers(edge,h-edge,400))]; draw([p for p in a if np.median(v[p[1]-y0-8:p[1]-y0+9,p[0]-x0-8:p[0]-x0+9])*14848>60],4,'anywhere')
            key+=[dict(subject=n,x=x,y=y,kind=k,layer=l) for x,y,k,l in got]
        (K/'places.json').write_text(json.dumps(key)); print(len(key),'places')
    if what=='shots':                                                             # the sharpest plane at each place, in the picture's colours
        from matrix4 import matrix
        key=json.loads((K/'places.json').read_text())
        for n in SUB:
            x0,y0,w,h=frame(n); P=[k for k in key if k['subject']==n]; best=[(0,0,None)]*len(P); disc=np.hypot(*np.mgrid[-14:15,-14:15])<=14; M=matrix(n)[0].astype('f4'); m=HALF+10
            for q,o in planes(n):
                g=o[...,1]
                for i,k in enumerate(P):
                    X,Y=k['x']-x0,k['y']-y0; c=np.ascontiguousarray(g[Y-32:Y+33,X-32:X+33]); e=float(np.sqrt(np.mean((cv2.GaussianBlur(c,(0,0),1)-cv2.GaussianBlur(c,(0,0),4))[18:47,18:47][disc]**2)))
                    if e>best[i][0]: best[i]=(e,q,o[Y-m:Y+m,X-m:X+m].copy())
            lay=np.array(arm(n,'today')); 
            for k,(e,q,c) in zip(P,best): X,Y=k['x']-x0,k['y']-y0; lay[Y-m:Y+m,X-m:X+m]=c@M; k['plane']=int(q)
            np.save(R5/('shots-%s.npy'%n),lay); print(n,'done',flush=True)
        (K/'places.json').write_text(json.dumps(key))
    if what=='develop':
        old=pathlib.Path('G:/strehl-work/qf-glintrule/fin')
        if True:
            for n in SUB:
                S=photograph(n); x0,y0,w,h=frame(n)
                for t in TON:
                    for a in ('shots','bounded','bounded, no layer'):
                        if a!='shots' and t=='as-developed': continue
                        v=np.load(R5/('shots-%s.npy'%n)) if a=='shots' else np.ascontiguousarray(arm(n,a)); np.save(R5/('dev-%s-%s-%s.npy'%(n,a.replace(', ','-').replace(' ','-'),t)),drawn(S,x0,y0,v,(x0,y0,w,h),tones(n)[t])); print(n,a,t,flush=True)
    if what=='sheets':
        old=pathlib.Path('G:/strehl-work/qf-glintrule/fin'); L=json.loads((K/'places.json').read_text()); mix=[L[i] for i in r.permutation(len(L))]; half=len(mix)//2; allk=[]; cache={}
        def pic(n,a,t):
            if (n,a,t) not in cache:
                s=a.replace(', ','-').replace(' ','-'); f=R5/('dev-%s-%s-%s.npy'%(n,s,t)); f=f if f.exists() else (FIN if t=='as-developed' else old)/n/'seen'/('%s-%s.npy'%(s,t)); cache[n,a,t]=np.load(f,mmap_mode='r')
            return cache[n,a,t]
        for j,part in enumerate((mix[:half],mix[half:])):
            part=[dict(k) for k in part]; again=[dict(part[i],kind='again',of=(part[i]['x'],part[i]['y'])) for i in r.choice(len(part),3,replace=False)]; blur=[dict(part[i],kind='blurred') for i in r.choice(len(part),3,replace=False)]; part+=again+blur; part=[part[i] for i in r.permutation(len(part))]; cells=[]
            for k in part:
                k['n']=len(allk)+1; o=[int(i) for i in r.permutation(3)]; T=TRIO[k['layer']]; k['order']=[T[i] for i in o]; bad=int(r.integers(3)); k['bad']='ABC'[bad] if k['kind']=='blurred' else ''; x0,y0,*_=frame(k['subject']); X,Y=k['x']-x0,k['y']-y0; s=np.s_[Y-HALF:Y+HALF,X-HALF:X+HALF]; rows=[]
                for t in TON:
                    c=[np.asarray(pic(k['subject'],'shots',t)[s])]
                    for q,a in enumerate(k['order']):
                        im=np.asarray(pic(k['subject'],'today' if k['bad'] else a,t)[s]); c.append(cv2.GaussianBlur(im,(0,0),2) if k['bad'] and q==bad else im)
                    rows.append(np.hstack([np.pad(v.repeat(3,0).repeat(3,1),((0,4),(0,4),(0,0))) for v in c]))
                im=np.vstack(rows); hd=np.zeros((24,im.shape[1],3),'u1'); [cv2.putText(hd,z,(8+220*i,17),0,.55,(255,255,0),1,16) for i,z in enumerate(('%d  R'%k['n'],'A','B','C'))]; cells.append(np.pad(np.vstack([hd,im]),((0,14),(0,0),(0,0)),constant_values=90)); allk.append(k)
            for i in range(0,len(cells),2): cv2.imwrite(str(D/('half%d-%02d.png'%(j+1,i//2+1))),np.vstack(cells[i:i+2])[...,::-1])
        (K/'key.json').write_text(json.dumps(allk,indent=0)); print(len(allk),'numbers')
    if what=='tell':
        key=json.loads((K/'key.json').read_text()); an={a['n']:a for f in sys.argv[2:] for a in json.loads(pathlib.Path(f).read_text())}; T={}
        for k in key:
            a=an[k['n']]; nm=lambda s:[k['order']['ABC'.index(c)] for c in s if c in 'ABC']; b,w=nm(a['best']),nm(a['worst'])
            print('%3d %-9s %d,%d plane %d %-15s layer %d | best %-32s worst %-32s | %s%s'%(k['n'],k['subject'],k['x'],k['y'],k['plane'],k['kind'],k['layer'],' & '.join(b) or 'alike',' & '.join(w) or '-',a['why'],' | blurred %s, said %s'%(k['bad'],a['worst']) if k['bad'] else ''))
            if k['kind'] in ('again','blurred'): continue
            t0,t3,t4=TRIO[k['layer']]; s={z:(z in b)-(z in w) for z in (t0,t3,t4)}
            for word,p,q in (('round 4 against round 3',t4,t3),('round 4 against today',t4,t0),('round 3 against today',t3,t0)):
                for g in (k['subject'],'ALL'):
                    for l in ('with layer' if k['layer'] else 'no layer','both'):
                        for kd in (k['kind'],'every kind'): v=T.setdefault((word,g,l,kd),[0,0,0]); v[0 if s[p]>s[q] else 2 if s[p]<s[q] else 1]+=1
        for q,v in sorted(T.items()):
            if q[3]=='every kind' or (q[1]=='ALL' and q[2]=='both'): print('%-24s %-9s %-10s %-15s better %d, alike %d, worse %d'%(*q,*v))
