import json,re
from math import hypot
R='G:/strehl-work/qf-strayplanes/'
key=json.load(open(R+'keys/set-21/key.json')); key=key.get('hands',key)
FAULT=re.compile(r'^\s*(\d{1,3})\s*\|\s*(stepped|flat|smeared|colour|form)\s*\|\s*(\d+)\s*,\s*(\d+)\s*\|\s*(\d+)\s*x\s*(\d+)\s*\|\s*1x\s+(yes|no)',re.I)
FAM={'stepped':'stepped','flat':'smooth','smeared':'smooth','colour':'other','form':'other'}
touch=lambda a,b: hypot(a['x']-b['x'],a['y']-b['y'])<=15 or (abs(a['x']-b['x'])<(a['w']+b['w'])/2 and abs(a['y']-b['y'])<(a['h']+b['h'])/2)
said=[]
for h in '3456':
    k=key.get(h) or key.get('hand-'+h); rows={r['card']:r for r in k['rows']}
    for l in open(R+f'answers/answers-{h}.txt',encoding='utf-8'):
        m=FAULT.match(l)
        if not m or rows[int(m[1])]['why']: continue
        r=rows[int(m[1])]; x,y,s=r['at']
        said.append(dict(file=r['file'],place=r['name'],hand=h,kind=m[2].lower(),x=int(m[3])+x-s//2,y=int(m[4])+y-s//2,w=int(m[5]),h=int(m[6]),one=m[7].lower()=='yes'))
def own(said):
    out=[]
    for f,o in(('chosen','second'),('second','chosen')):
        left=[p for p in said if p['file']==f]
        while left:
            one=[left.pop(0)]
            for g in list(left):
                if FAM[g['kind']]==FAM[one[0]['kind']] and touch(g,one[0]): one.append(g); left.remove(g)
            if not any(g['file']==o and FAM[g['kind']]==FAM[one[0]['kind']] and any(touch(g,p) for p in one) for g in said): out.append(one[0]|{'hands':{g['hand'] for g in one}})
    return out
def places(some):
    left,n=list(some),0
    while left:
        one,n=[left.pop()],n+1
        for f in one:
            near=[g for g in left if touch(f,g)]; left=[g for g in left if g not in near]; one+=near
    return n
a,b=own(said),own([f for f in said if f['hand']!='3'])
for f in('chosen','second'):
    A=[p for p in a if p['file']==f]; hard=[p for p in A if p['kind'] in('flat','stepped')]; soft=[p for p in A if p not in hard]
    print(f,'own',len(A),'hard',len(hard),'as places',places(hard),'on tiles',len({p['place'] for p in hard}),'| other',len(soft),'as places',places(soft),'on tiles',len({p['place'] for p in soft}))
    w=[p for p in A if p['hands']-{'3'}]; print('   asked and named by a hand but 3:',len(w),'hard places',places([p for p in w if p['kind'] in('flat','stepped')]),'other places',places([p for p in w if p['kind'] not in('flat','stepped')]))
    new=[p for p in b if p['file']==f and not any(FAM[q['kind']]==FAM[p['kind']] and touch(p,q) for q in A)]
    print('   new without hand 3',len(new),[(p['kind'],p['x'],p['y'],p['w'],p['h'],p['one']) for p in new])
