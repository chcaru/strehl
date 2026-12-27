from rv import *
a = {1:'B: A has a dull glint and faint lines',2:'alike',3:'alike',4:'alike',5:'A',6:'B: A has a torn glint and swirls',7:'A: B has a dull glint and faint lines',8:'B',9:'A',10:'alike',11:'alike',12:'alike',13:'B',14:'A: square ring in B',15:'A: B lays a glow over the glints',16:'B: arcs under the glint in A',17:'alike',18:'alike',19:'B',20:'B: glints are swollen and ringed in A',21:'B: swollen glints in A',22:'alike',23:'B: torn glint in A',24:'alike',25:'B: torn and square glints in A',26:'alike',27:'B: glow over the glints in A',28:'alike',29:'alike',30:'alike',31:'B: A smears the glints',32:'A',33:'A: faint net round small glints in B',34:'B: a glint is a ball in A',35:'alike',36:'B: rings in A'}
d = bench.judge(R / 'decks' / 'scarab-3-today-on')
r = d.read(a, by='the reviewer, who had seen six named places before and knew what the switch does', before=0); print(r)
for q in r.rows: print({k: q.get(k) for k in ('n','kind','words','check','x','y','new is','why')})
