"""G. A second blind look for the arm "rule + room": the 85 places of blind5.py (drawn before this arm was made, by a rule that does not know it), round 3, round 4 and the rule with room, in a hidden order, by judges that saw nothing before. As developed and 2 stops brighter (there is no dark version of the new arm). Places where no two of the three differ by 20 of 255 in the frame are left out and counted as alike.
Checks: five places a second time, five where all three are round 3 and one is blurred.
    python -B blind6.py sheets | tell <answers.json> ..."""
from lib5 import *
D=R5/'blind6'; K=R5/'kept-apart'; HALF=36; TON=('as-developed','bright'); r=np.random.default_rng(77); TRIO={1:('rule','bounded','roomy'),0:('rule, no layer','bounded, no layer','roomy, no layer')}; old=pathlib.Path('G:/strehl-work/qf-glintrule/fin'); slug=lambda a:a.replace(', ','-').replace(' ','-'); cache={}
def pic(n,a,t):
    if (n,a,t) not in cache:
        F=[R5/('dev-%s-%s-%s.npy'%(n,slug(a),t)),FIN/n/'seen'/('%s-%s.npy'%(slug(a),t)),old/n/'seen'/('%s-%s.npy'%(slug(a),t))]; cache[n,a,t]=np.load(next(f for f in F if f.exists()),mmap_mode='r')
    return cache[n,a,t]
if sys.argv[1]=='sheets':
    L=json.loads((K/'places.json').read_text()); part=[]; same=[]
    for k in L:
        x0,y0,*_=frame(k['subject']); X,Y=k['x']-x0,k['y']-y0; v=[np.asarray(pic(k['subject'],a,'as-developed')[Y-HALF:Y+HALF,X-HALF:X+HALF]).astype('i2') for a in TRIO[k['layer']]]; d=[(np.abs(v[i]-v[j]).max(2)>=20).sum() for i,j in ((0,1),(0,2),(1,2))]; k['differ']=[int(q) for q in d]; (part if max(d)>=9 else same).append(k)
    (K/'same6.json').write_text(json.dumps(same)); print(len(part),'places shown,',len(same),'alike by the numbers')
    part+=[dict(part[i],kind='again') for i in r.choice(len(part),5,replace=False)]+[dict(part[i],kind='blurred') for i in r.choice(len(part),5,replace=False)]; part=[part[i] for i in r.permutation(len(part))]; cells=[]
    for i,k in enumerate(part):
        k['n']=i+1; o=[int(j) for j in r.permutation(3)]; k['order']=[TRIO[k['layer']][j] for j in o]; bad=int(r.integers(3)); k['bad']='ABC'[bad] if k['kind']=='blurred' else ''; x0,y0,*_=frame(k['subject']); X,Y=k['x']-x0,k['y']-y0; s=np.s_[Y-HALF:Y+HALF,X-HALF:X+HALF]; rows=[]
        for t in TON:
            c=[np.asarray(pic(k['subject'],'shots',t)[s])]
            for q,a in enumerate(k['order']): im=np.asarray(pic(k['subject'],TRIO[k['layer']][0] if k['bad'] else a,t)[s]); c.append(cv2.GaussianBlur(im,(0,0),2) if k['bad'] and q==bad else im)
            rows.append(np.hstack([np.pad(v.repeat(4,0).repeat(4,1),((0,4),(0,4),(0,0))) for v in c]))
        im=np.vstack(rows); hd=np.zeros((24,im.shape[1],3),'u1'); [cv2.putText(hd,z,(8+292*j,17),0,.55,(255,255,0),1,16) for j,z in enumerate(('%d  R'%k['n'],'A','B','C'))]; cells.append(np.pad(np.vstack([hd,im]),((0,14),(0,0),(0,0)),constant_values=90))
    h=(len(cells)+1)//2; h+=h%2
    for j,C in enumerate((cells[:h],cells[h:])):
        for i in range(0,len(C),2): cv2.imwrite(str(D/('half%d-%02d.png'%(j+1,i//2+1))),np.vstack(C[i:i+2])[...,::-1])
    (K/'key6.json').write_text(json.dumps(part)); print(len(part),'numbers')
else:
    key=json.loads((K/'key6.json').read_text()); an={a['n']:a for f in sys.argv[2:] for a in json.loads(pathlib.Path(f).read_text())}; same=json.loads((K/'same6.json').read_text()); T={}
    for k in key:
        a=an[k['n']]; nm=lambda s:[k['order']['ABC'.index(c)] for c in s if c in 'ABC']; b,w=nm(a['best']),nm(a['worst'])
        print('%3d %-9s %d,%d %-15s layer %d | best %-34s worst %-34s | %s%s'%(k['n'],k['subject'],k['x'],k['y'],k['kind'],k['layer'],' & '.join(b) or 'alike',' & '.join(w) or '-',a['why'],' | blurred %s, said %s'%(k['bad'],a['worst']) if k['bad'] else ''))
        if k['kind'] in ('again','blurred'): continue
        t3,t4,tr=TRIO[k['layer']]; s={z:(z in b)-(z in w) for z in (t3,t4,tr)}
        for word,p,q in (('rule + room against round 3',tr,t3),('rule + room against round 4',tr,t4),('round 4 against round 3',t4,t3)):
            for g in (k['subject'],'ALL','with layer' if k['layer'] else 'no layer'): v=T.setdefault((word,g),[0,0,0]); v[0 if s[p]>s[q] else 2 if s[p]<s[q] else 1]+=1
    for q,v in sorted(T.items()): print('%-28s %-10s better %d, alike %d (and %d alike by the numbers), worse %d'%(*q,v[1-1],v[1],sum(q[1] in ('ALL',k['subject'],'with layer' if k['layer'] else 'no layer') for k in same),v[2]))
