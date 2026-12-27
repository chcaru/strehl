from rv import *
a = {n: 'alike' for n in range(1, 49)} | {3:'A: a small false dash in B',7:'B: glints swollen in A',8:'A: torn and ringed glints in B',9:'A',11:'A',12:'A: dark holes in the blue glint of B',14:'B',20:'B: dark holes in the blue glint of A',21:'A: torn glints in B',23:'A: torn glints in B',25:'A: faint points on the skin are gone in B',28:'B: torn glints in A',30:'A: a thread and faint points are gone in B',33:'A: swirls in B',34:'B: hairs have flat holes in A',37:'B: a hatched patch in A',39:'A: the freckles under the glint are wiped in B',41:'B: a small false squiggle in A',42:'B',43:'A',44:'A: points and the green scale are clearer',45:'B'}
d = bench.judge(R / 'decks' / 'scarab-3-cure-on')
r = d.read(a, by='the reviewer, who had seen six named places before and knew what the switches do', before=0); print(r)
key = {q['n']: q for q in d.key}
for q in sorted((q for q in r.rows if q['n']), key=lambda q: (q['kind'], q['n'])): print(q['n'], q['kind'], q.get('words') or '', q['check'], (q['x'], q['y']), q.get('new is', q.get('is', '')), '|', q['why'])
