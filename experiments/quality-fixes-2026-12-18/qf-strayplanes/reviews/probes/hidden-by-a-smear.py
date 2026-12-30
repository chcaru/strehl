import json,re
from math import hypot
R='G:/strehl-work/qf-strayplanes/'
key=json.load(open(R+'keys/set-21/key.json'))
if 'hands' in key: key=key['hands']
FAULT=re.compile(r'^\s*(\d{1,3})\s*\|\s*(stepped|flat|smeared|colour|form)\s*\|\s*(\d+)\s*,\s*(\d+)\s*\|\s*(\d+)\s*x\s*(\d+)\s*\|\s*1x\s+(yes|no)',re.I)
FAM={'stepped':'stepped','flat':'smooth','smeared':'smooth','colour':'other','form':'other'}
touch=lambda a,b: hypot(a['x']-b['x'],a['y']-b['y'])<=15 or (abs(a['x']-b['x'])<(a['w']+b['w'])/2 and abs(a['y']-b['y'])<(a['h']+b['h'])/2)
said=[]
for h in '3456':
    k=key.get(h) or key.get('hand-'+h) or key.get(int(h))
    rows={r['card']:r for r in k['rows']}
    for l in open(R+f'answers/answers-{h}.txt',encoding='utf-8'):
        m=FAULT.match(l)
        if not m: continue
        r=rows[int(m[1])]
        if r['why']: continue
        x,y,*s=r['at']; s=s[0] if s else 200
        said.append(dict(file=r['file'],hand=h,kind=m[2].lower(),x=int(m[3])+x-s//2,y=int(m[4])+y-s//2,w=int(m[5]),h=int(m[6]),one=m[7].lower()=='yes'))
def look(said,word):
    print(word,len(said))
    for kind in('flat','stepped'):
        sec=[f for f in said if f['file']=='second' and f['kind']==kind]
        cho=[f for f in said if f['file']=='chosen']
        same=lambda f:[g for g in cho if FAM[g['kind']]==FAM[kind] and touch(f,g)]
        d=[f for f in sec if same(f)]
        big=[f for f in d if all(g['w']*g['h']>4*f['w']*f['h'] for g in same(f))]
        anyb=[f for f in d if any(g['w']*g['h']>4*f['w']*f['h'] for g in same(f))]
        noflat=[f for f in d if not any(g['kind']==kind for g in same(f))]
        print(kind,'names',len(sec),'touch the chosen',len(d),'all over 4x',len(big),'some over 4x',len(anyb),'only smears of the chosen touch',len(noflat))
        for f in big: print('   ',f['hand'],f['x'],f['y'],f['w'],f['h'],'1x' if f['one'] else '')
look(said,'all'); look([f for f in said if f['hand']!='3'],'without hand 3')
print('----')
def hard(said):
    cho=[f for f in said if f['file']=='chosen']; out={'own':[],'hidden':[]}
    for f in said:
        if f['file']!='second' or f['kind'] not in('flat','stepped'): continue
        s=[g for g in cho if FAM[g['kind']]==FAM[f['kind']] and touch(f,g)]
        if not s: out['own'].append(f)
        elif all(g['w']*g['h']>4*f['w']*f['h'] for g in s) or not any(g['kind']==f['kind'] for g in s): out['hidden'].append(f)
    return out
a=hard(said); b=hard([f for f in said if f['hand']!='3'])
P=lambda L:[(f['hand'],f['kind'],f['x'],f['y'],f['w'],f['h'],f['one']) for f in L]
print('hidden, all',P(a['hidden'])); print('own by all',P(a['own']))
print('own only without hand 3',P([f for f in b['own'] if f not in a['own']])); print('hidden without hand 3',P([f for f in b['hidden'] if f not in a['hidden']]))
