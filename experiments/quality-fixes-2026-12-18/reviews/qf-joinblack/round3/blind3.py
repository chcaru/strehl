"""A. The blind second look: three pictures of each place in a hidden order, a single shot in focus beside them where one is.
The rule for the places, written before any was looked at (seed 5512). For each subject 32: 12 drawn from the places where today and the rule differ as shown, 12 from those where the rule and the rule without the layer differ, 8 glints drawn from all glints. "Differ as shown" is the author's rule (20 of 255 in any of three displays, 9 px joined). None within 40 px of a place the author looked at or named, none nearer than 500 px to a cut edge (glints: 300, for they are judged at the glint), none within 60 px of another.
    python -B blind3.py make <subject> | tell <subject> <answers.json>"""
from lib3 import *
ARMS=('today','rule','rule, no layer'); TON=('as-developed','dark','bright'); HALF=30
def spots(n,a,b,edge=500):
    d=np.max([np.abs(np.asarray(seen(n,a,t)).astype('i2')-seen(n,b,t)).max(2) for t in TON],0); m=d>=20; m[:edge]=m[-edge:]=m[:,:edge]=m[:,-edge:]=False
    lab,k=nd.label(m,np.ones((3,3))); size=nd.sum_labels(m,lab,np.arange(k+1)); lab,k=nd.label(nd.binary_dilation((size>=9)[lab]&m,np.ones((3,3)),4)); x0,y0,*_=frame(n)
    return [(int(c[1])+x0,int(c[0])+y0) for c in nd.center_of_mass(d*(d>=20),lab,range(1,k+1))]
def theirs(n):
    out=[(4137,4517),(3960,4561),(4869,4976),(3889,5698),(4143,4786),(4240,4515),(4266,4286),(4263,5029),(4100,4904),(4595,4212),(3835,5157)] if n=='scarab' else [(1820,5552),(3155,4707),(3274,3108),(1809,2686),(2661,3770),(2906,3739),(3002,3317),(2969,3612),(3000,3477),(3004,3535),(2902,3003),(2956,3745),(2798,3009),(2227,3786),(2118,4684),(3133,5389),(2273,5269),(2824,3109),(2197,4558),(2635,5151),(2949,4557),(2732,3238),(2460,3153),(2956,4769),(2833,2538)]
    for f in (A/n).glob('blind-*-key.json'): out+=[tuple(k[:2]) for k in json.loads(f.read_text())]
    return out
if __name__=='__main__':
    n=sys.argv[2]; D=R/('blind-'+n); D.mkdir(exist_ok=True); K=R/'kept-apart'; K.mkdir(exist_ok=True)
    if sys.argv[1]=='make':
        r=np.random.default_rng(5512); no=theirs(n); got=[]
        def draw(pool,k,kind):
            pool=[p for p in pool if all(np.hypot(p[0]-q[0],p[1]-q[1])>40 for q in no)]; print(n,kind,len(pool),'to draw from')
            for i in r.permutation(len(pool)):
                p=pool[i]
                if sum(g[2]==kind for g in got)<k and all(np.hypot(p[0]-q[0],p[1]-q[1])>60 for q in got): got.append((*p,kind))
        draw(spots(n,'today','rule'),12,'today, rule'); draw(spots(n,'rule','rule, no layer'),12,'rule, no layer')
        P=glints(n)[0]; draw([tuple(map(int,p[:2])) for p in P if cut_edge(n,*p[:2])>300],8,'glint'); got=[got[i] for i in r.permutation(len(got))]; S=photograph(n); key=[]; cells=[]
        for k,(x,y,kind) in enumerate(got,1):
            o=[int(v) for v in r.permutation(3)]; near=np.hypot(P[:,0]-x,P[:,1]-y); g=shot(n,int(P[near.argmin(),0]),int(P[near.argmin(),1])) if near.min()<=24 else None; rows=[]
            for t in TON:
                q=np.full((6*HALF,6*HALF,3),40,'u1') if g is None else drawn(S,*g[:3],(x-HALF,y-HALF,2*HALF,2*HALF),tones(n)[t]).repeat(3,0).repeat(3,1)
                if g is not None:                                                    # the shot's cut ends 48 px from the glint: what it does not cover is grey
                    m=np.zeros((2*HALF,2*HALF),bool); a,b=g[0]-x+HALF,g[1]-y+HALF; m[max(b,0):max(b+96,0),max(a,0):max(a+96,0)]=True; q[~m.repeat(3,0).repeat(3,1)]=40
                rows.append(np.hstack([q]+[np.pad(cutout(seen(n,ARMS[i],t),n,x,y,HALF),((0,0),(4,0),(0,0))) for i in o]))
            im=np.vstack(rows); w=im.shape[1]; h=np.zeros((24,w,3),'u1'); [cv2.putText(h,s,(8+184*i,17),0,.5,(255,255,0),1) for i,s in enumerate(('%d  R'%k,'A','B','C'))]; cells.append(np.pad(np.vstack([h,im]),((0,10),(0,14),(0,0)),constant_values=90)); key.append(dict(n=k,x=x,y=y,kind=kind,order=[ARMS[i] for i in o],shot=g is not None))
        for i in range(0,len(cells),4): cv2.imwrite(str(D/('sheet-%d.png'%(i//4+1))),np.vstack([np.hstack(cells[i:i+2]),np.hstack(cells[i+2:i+4])])[...,::-1])
        (K/(n+'.json')).write_text(json.dumps(key,indent=0)); print(len(key),'places, shots at',sum(k['shot'] for k in key))
    else:
        key=json.loads((K/(n+'.json')).read_text()); an={a['n']:a for a in json.loads(pathlib.Path(sys.argv[3]).read_text())}; tab={}
        for k in key:
            a=an[k['n']]; name=lambda s:[k['order']['ABC'.index(c)] for c in s if c in 'ABC']; best,worst=name(a['best']),name(a['worst'])
            for p,q in (('today','rule'),('rule','rule, no layer'),('today','rule, no layer')):
                v={**{z:0 for z in ARMS},**{z:1 for z in best},**{z:-1 for z in worst}}; w=p if v[p]>v[q] else q if v[q]>v[p] else 'alike'; tab.setdefault((k['kind'],p+' against '+q),[]).append(w)
            print('%2d %d,%d %-14s shot %d | best %-32s worst %-20s | %s'%(k['n'],k['x'],k['y'],k['kind'],k['shot'],' & '.join(best) or 'alike',' & '.join(worst) or '-',a['why']))
        for (kind,pair),v in sorted(tab.items(),key=lambda q:q[0][1]): print('%-34s %-15s'%(pair,kind),{w:v.count(w) for w in sorted(set(v))})
        for pair in dict.fromkeys(k[1] for k in tab): v=[w for k,u in tab.items() if k[1]==pair for w in u]; print('ALL',pair,{w:v.count(w) for w in sorted(set(v))})
