import json,re,collections
from math import hypot
R='G:/strehl-work/qf-strayplanes/'
touch=lambda a,b: hypot(a['at'][0]-b['at'][0],a['at'][1]-b['at'][1])<=15 or (abs(a['at'][0]-b['at'][0])<(a['size'][0]+b['size'][0])/2 and abs(a['at'][1]-b['at'][1])<(a['size'][1]+b['size'][1])/2)
def groups(some):
    left,out=list(some),[]
    while left:
        one=[left.pop()]
        for f in one:
            near=[g for g in left if touch(f,g)]; left=[g for g in left if g not in near]; one+=near
        out.append(one)
    return out
F=re.compile(r'^\s*(\d{1,3})\s*\|\s*(A|B|both alike|both, more on A|both, more on B|neither)\s*\|\s*1x\s+(yes|no)',re.I)
got=[]
for h in '78':
    note={r['card']:r for r in json.load(open(R+f'keys/set-21/key-{h}.json'))}
    for l in open(R+f'answers/answers-{h}.txt',encoding='utf-8'):
        m=F.match(l)
        if not m: continue
        r=note[int(m[1])]
        if r.get('why'): continue
        s=m[2].upper()[-1] if m[2].upper() in('A','B') or 'more on' in m[2].lower() else None
        got.append(r|{'on':r[s] if s else None,'alone':len(m[2])==1,'one':m[3].lower()=='yes','h':h})
price=[(5274,3954),(3038,1478)]
at=lambda p:any(hypot(p['at'][0]-a,p['at'][1]-b)<=50 or (abs(p['at'][0]-a)<p['size'][0]/2 and abs(p['at'][1]-b)<p['size'][1]/2) for a,b in price)
for f in('chosen','second'):
    ok=[p for p in got if p['file']==f==p['on'] and not at(p)]
    hard=[p for p in ok if p['kind']=='stepped' or p['kind']=='flat' and p['alone']]
    soft=[p for p in ok if p not in hard]
    for w,L in(('hard',hard),('other',soft)):
        gs=groups(L); c=collections.Counter(); one=collections.Counter(); both=collections.Counter(); al=0
        for q in gs:
            k=q[0]['of']; c[k]+=1; one[k]+=any(p['one'] for p in q); both[k]+=len({h for p in q for h in p['hands']})>1; al+=any(p['alone'] for p in q)
        print(f,w,'places',len(gs),dict(c),'| at 1 time',sum(one.values()),dict(one),'| named by both readers',sum(both.values()),'| alone at',al, '| tiles', len({(p['of'],p['place']) for p in L}))
        if f=='second':
            for q in gs: print('   ',[(p['h'],p['card'],p['kind'],p['at'],p['size'],p['hands'],'alone' if p['alone'] else 'more','1x' if p['one'] else '') for p in q])
        if f=='chosen' and w=='hard':
            print('   seen at 1 time and by both readers',[(q[0]['at'],q[0]['place'],q[0]['of'],q[0]['kind']) for q in gs if any(p['one'] for p in q) and len({h for p in q for h in p['hands']})>1])
            print('   by lot, by form',[(q[0]['at'],q[0]['size'],q[0]['of'],q[0]['kind'],any(p['one'] for p in q)) for q in gs if q[0]['of'] in('lot','form','outline')])
