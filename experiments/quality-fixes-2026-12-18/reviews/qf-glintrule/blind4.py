"""C. The blind look that weighs veils and lines. Arms 1, 4 and 5 in a hidden order beside one kept plane (the sharp one there, in the picture's colours).
The rule for the places, written before any was drawn (seed 2512). For each subject 20, all 150 px or more from a cut side and 60 px apart:
  4 veils: from the patches where arm 5 lays a veil or takes one away (truth4.py on arm 5), any sign;   4 other patches of the same search;
  4 lines: from the lists of lines that arm 5 loses against today or wins (thin.py), half from each list where both have enough;
  4 where arm 4 and arm 5 differ as shown (20 of 255 in any display, 9 px joined);   4 glints from all glints.
And two checks: one of these places a second time in another order, and one place where all three are today's and one of them is blurred by hand.
The places of the author are not kept out here: a veil list has few. How many fall within 40 px of one is told.
    python -B blind4.py make | tell <answers.json>"""
from lib4 import *
AR=('today','rule, guard','rule, no layer'); TON=('as-developed','dark','bright'); HALF=36; D=R4/'blind'; K=R4/'kept-apart'
def spots(n,a,b,edge=150):
    d=np.max([np.abs(np.asarray(seen(n,a,t)).astype('i2')-seen(n,b,t)).max(2) for t in TON],0); m=d>=20; m[:edge]=m[-edge:]=m[:,:edge]=m[:,-edge:]=False
    lab,k=nd.label(m,np.ones((3,3))); size=nd.sum_labels(m,lab,np.arange(k+1)); lab,k=nd.label(nd.binary_dilation((size>=9)[lab]&m,np.ones((3,3)),4)); x0,y0,*_=frame(n)
    return [(int(c[1])+x0,int(c[0])+y0) for c in nd.center_of_mass(d*(d>=20),lab,range(1,k+1))]
def patches(n):
    import re
    s=(R4/('truth-%s-rule-no-layer.txt'%n)).read_text().splitlines(); f=lambda q:[(int(v[1]),int(v[2])) for l in s for v in [re.search(q,l)] if v]
    return f(r'^VEIL.*? at (\d+),(\d+)')+f(r'^TAKEN.*? at (\d+),(\d+)')+f(r'[Tt]aken away at (\d+),(\d+)'),[(int(v[1]),int(v[2]),int(v[3])) for l in s for v in [re.match(r'(\d+),(\d+)\s+\d+ px, sharp plane (\d+)',l)] if v]
if __name__=='__main__':
    from matrix4 import matrix
    from mine import guard
    guard(6); D.mkdir(exist_ok=True); K.mkdir(exist_ok=True)
    if sys.argv[1]=='make':
        r=np.random.default_rng(2512); key=[]; cells=[]
        for n in ('dragonfly','beetle','scarab'):
            got=[]; v,al=patches(n); z=np.load(R4/('thin-%s.npz'%n)); x0,y0,w,h=frame(n); th=json.loads((R4/('thin-%s.json'%n)).read_text())['today > rule, no layer']; P=glints(n)[0]
            def draw(pool,k,kind):
                c=0; pool=[p for p in pool if cut_edge(n,*p[:2])>150]; print(n,kind,len(pool),'to draw from',flush=True)
                for i in r.permutation(len(pool)):
                    p=pool[i]
                    if c<k and all(np.hypot(p[0]-q[0],p[1]-q[1])>60 for q in got): got.append((int(p[0]),int(p[1]),kind)); c+=1
                return c
            near=lambda p,L:any(np.hypot(p[0]-q[0],p[1]-q[1])<6 for q in L); draw(v,4,'veil'); draw([p for p in al if not near(p,v)],4,'patch')
            c=draw([p[1:3] for p in th[0]],2,'line, lost'); draw([p[1:3] for p in th[1]],4-c,'line, won'); draw(spots(n,AR[1],AR[2]),4,'4 against 5'); draw([tuple(map(int,p[:2])) for p in P],4,'glint')
            order=[got[i] for i in r.permutation(len(got))]; order+=[(*got[int(r.integers(len(got)))][:2],'again'),(*got[int(r.integers(len(got)))][:2],'blurred')]
            hd=head(n); w_,h_=hd['rect'][2:]; N=w_*h_; M=matrix(n)[0].astype('f4'); by={f['plane']:f for f in hd['frames']}; g_=open(B/'store3'/n/'planes.bin','rb'); S=photograph(n)
            def cutplane(p,X,Y,k):
                g=np.zeros((2*h_,2*w_,3),'f4')
                for (dx,dy,c),q in zip(hd['sites'],by[p]['blocks']):
                    g_.seek(q[0]); l=q[1]
                    if l>N: b=np.frombuffer(g_.read(4*N),'<f4')
                    else: b=np.frombuffer(g_.read(2*N),'<u2').astype('f4'); i=np.frombuffer(g_.read(4*l),'<u4'); b[i]=np.frombuffer(g_.read(4*l),'<f4')
                    g[dy::2,dx::2,c]=b.reshape(h_,w_)
                return np.ascontiguousarray(np.rot90(g)[Y-k:Y+k,X-k:X+k])@M
            for x,y,kind in order:
                X,Y=x-x0,y-y0; q=[p[2] for p in al if np.hypot(p[0]-x,p[1]-y)<6]; e=np.hypot(P[:,0]-x,P[:,1]-y)
                if q: p=q[0]
                elif e.min()<8: p=int(P[e.argmin(),2])
                else: s=np.s_[:,Y-8:Y+9,X-8:X+9]; p=int(z['Q'][s].flat[z['S'][s].argmax()])
                o=[int(i) for i in r.permutation(3)]; bad=int(r.integers(3)); g=cutplane(p,X,Y,HALF+10); rows=[]
                for t in TON:
                    c=[drawn(S,x-HALF-10,y-HALF-10,g,(x-HALF,y-HALF,2*HALF,2*HALF),tones(n)[t]).repeat(3,0).repeat(3,1)]
                    for j,i in enumerate(o):
                        im=np.asarray(seen(n,'today' if kind=='blurred' else AR[i],t)[Y-HALF:Y+HALF,X-HALF:X+HALF])
                        if kind=='blurred' and j==bad: im=cv2.GaussianBlur(im,(0,0),2)
                        c.append(np.pad(im.repeat(3,0).repeat(3,1),((0,0),(4,0),(0,0))))
                    rows.append(np.pad(np.hstack(c),((0,4),(0,0),(0,0))))
                k=len(key)+1; im=np.vstack(rows); hd2=np.zeros((24,im.shape[1],3),'u1'); [cv2.putText(hd2,s,(8+220*i,17),0,.55,(255,255,0),1,16) for i,s in enumerate(('%d  R'%k,'A','B','C'))]; cells.append(np.pad(np.vstack([hd2,im]),((0,14),(0,0),(0,0)),constant_values=90)); key.append(dict(n=k,subject=n,x=x,y=y,kind=kind,plane=p,order=[AR[i] for i in o],bad='ABC'[bad] if kind=='blurred' else ''))
        mix=r.permutation(len(cells))                                                # subjects and kinds in no order; the number on a place is the key's
        for i in range(0,len(mix),2): cv2.imwrite(str(D/('sheet-%02d.png'%(i//2+1))),np.vstack([cells[j] for j in mix[i:i+2]])[...,::-1])
        (K/'key.json').write_text(json.dumps(key,indent=0)); print(len(key),'places; peak GB %.1f'%guard.peak)
    else:
        key=json.loads((K/'key.json').read_text()); an={a['n']:a for a in json.loads(pathlib.Path(sys.argv[2]).read_text())}; T={}
        for k in key:
            a=an[k['n']]; nm=lambda s:[k['order']['ABC'.index(c)] for c in s if c in 'ABC']; b,w=nm(a['best']),nm(a['worst'])
            print('%2d %-9s %d,%d %-11s best %-30s worst %-26s | %s'%(k['n'],k['subject'],k['x'],k['y'],k['kind'],' & '.join(b) or 'alike',' & '.join(w) or '-',a['why']), ('| blurred '+k['bad']+', said '+a['worst']) if k['bad'] else '')
            if k['kind'] in ('again','blurred'): continue
            s={z:(z in b)-(z in w) for z in AR}
            for p,q in ((AR[1],AR[0]),(AR[2],AR[0]),(AR[2],AR[1])):
                for g in (k['kind'],'ALL'): t=T.setdefault((k['subject'],q,p,g),[0,0,0]); t[0 if s[p]>s[q] else 2 if s[p]<s[q] else 1]+=1
        for (n,q,p,g),t in sorted(T.items(),key=lambda u:(u[0][0],u[0][2],u[0][1],u[0][3])): print('%-9s %-14s against %-12s %-12s better %d, alike %d, worse %d'%(n,p,q,g,*t))
