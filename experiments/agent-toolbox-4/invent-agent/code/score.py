import json,csv,numpy as np
k=json.load(open('hunt/KEY-do-not-open.json'))['faults']
for n in('phone','full'):
    f=list(csv.DictReader(open(f'hunt/found-{n}.csv'))); used=set(); hit=0; rows=[]
    for q in k:
        R=max(60,q['size']*1.0); b=[(np.hypot(int(g['x'])-q['x'],int(g['y'])-q['y']),i) for i,g in enumerate(f)]
        d,i=min(b); ok=d<R
        if ok: hit+=1; used.add(i)
        rows.append((q['kind'],q['level'],q['x'],q['y'],round(q['size'],1),(f[i]['what'],f[i]['sure'],round(d)) if ok else 'MISSED'))
    print('==',n,'found',hit,'of',len(k),'calls',len(f),'not planted',len(f)-len(used))
    for r in rows: print(r)
    print('other calls:',[(g['x'],g['y'],g['what'],g['sure']) for i,g in enumerate(f) if i not in used])
