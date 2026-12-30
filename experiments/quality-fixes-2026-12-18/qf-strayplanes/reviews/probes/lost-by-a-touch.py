"""Which names of either file were never put to a third person, because a box of theirs, or of a name joined to them, touches a box of the other file?"""
import json,re,sys
from math import hypot
R='G:/strehl-work/qf-strayplanes/'
key=json.load(open(R+'keys/set-21/key.json')); key=key.get('hands',key)
FAULT=re.compile(r'^\s*(\d{1,3})\s*\|\s*(stepped|flat|smeared|colour|form)\s*\|\s*(\d+)\s*,\s*(\d+)\s*\|\s*(\d+)\s*x\s*(\d+)\s*\|\s*1x\s+(yes|no)\s*(?:\|(.*))?',re.I)
FAM={'stepped':'stepped','flat':'smooth','smeared':'smooth','colour':'other','form':'other'}
def touch(a,b): return hypot(a['x']-b['x'],a['y']-b['y'])<=15 or (abs(a['x']-b['x'])<(a['w']+b['w'])/2 and abs(a['y']-b['y'])<(a['h']+b['h'])/2)
said=[]
for h in '3456':
    k=key.get(h) or key.get('hand-'+h); rows={r['card']:r for r in k['rows']}
    for l in open(R+f'answers/answers-{h}.txt',encoding='utf-8'):
        m=FAULT.match(l)
        if not m or rows[int(m[1])]['why']: continue
        r=rows[int(m[1])]; x,y,s=r['at']
        said.append(dict(file=r['file'],place=r['name'],hand=h,card=int(m[1]),kind=m[2].lower(),x=int(m[3])+x-s//2,y=int(m[4])+y-s//2,w=int(m[5]),h=int(m[6]),one=m[7].lower()=='yes',words=(m[8] or '').strip()))
fam=lambda p:FAM[p['kind']]
PINK=re.compile('magenta|pink|purple|violet',re.I); RED=re.compile(r'\bred',re.I); GREEN=re.compile('green|teal|blue|cyan',re.I)
def sign(p): return ''.join(c for c,q in (('p',PINK),('r',RED),('g',GREEN)) if q.search(p['words'].split('where')[0].split('shots')[0]))
def groups(f):
    left,out=[p for p in said if p['file']==f],[]
    while left:
        one=[left.pop(0)]
        for g in list(left):
            if fam(g)==fam(one[0]) and touch(g,one[0]): one.append(g); left.remove(g)
        out.append(one)
    return out
for f,o in(('second','chosen'),('chosen','second')):
    other=[p for p in said if p['file']==o]; n=[0,0,0]; lost=[]
    for one in groups(f):
        hit=[(p,g) for p in one for g in other if fam(g)==fam(p) and touch(p,g)]
        if not hit: n[0]+=1; continue
        n[1]+=1
        for p in one:
            mine=[g for g in other if fam(g)==fam(p) and touch(p,g)]
            why=None
            if not mine: why='touches nothing itself'
            elif all(g['w']*g['h']>4*p['w']*p['h'] or p['w']*p['h']>4*g['w']*g['h'] for g in mine): why='sizes over four times apart'
            elif fam(p)=='other' and all(g['kind']!=p['kind'] for g in mine): why='colour against form'
            elif p['kind']=='colour' and all(g['kind']!='colour' or (sign(g) and sign(p) and not set(sign(g))&set(sign(p))) for g in mine): why='another colour'
            elif p['kind'] in('flat','stepped') and all(g['kind']!=p['kind'] for g in mine): why='flat against smeared'
            if why: lost.append(p|{'lost':why})
    pl=[]
    for p in lost:
        q=next((q for q in pl if any(fam(p)==fam(z) and touch(p,z) for z in q)),None)
        (q.append(p) if q else pl.append([p]))
    print(f'\n{f}: groups own {n[0]}, on both {n[1]}; names lost by a loose touch {len(lost)}, at {len(pl)} places; seen at 1 time {sum(any(p["one"] for p in q) for q in pl)}, by both readers {sum(len({p["hand"] for p in q})>1 for q in pl)}, flat or stepped {sum(any(p["kind"] in("flat","stepped") for p in q) for q in pl)}')
    if f=='second' or len(sys.argv)>1:
        for q in pl:
            for p in q: print('  ',p['kind'],p['x'],p['y'],f"{p['w']}x{p['h']}",'hand',p['hand'],'1x' if p['one'] else '','|',p['lost'],'|',p['words'][:80],'|',p['place'])
            print()
print('\nNEAR 3981,3614');
for p in said:
    if hypot(p['x']-3981,p['y']-3614)<40: print('  ',p['file'],p['hand'],p['card'],p['kind'],p['x'],p['y'],p['w'],p['h'],'1x' if p['one'] else '',p['words'])
