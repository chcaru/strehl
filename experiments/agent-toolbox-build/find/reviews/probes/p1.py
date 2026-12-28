from lib import *
a = asker(); W, SAYS = A.ways(); print(sum(map(len, W.values())), 'ways')
print('as it is:'); base = {}
for s, r in SETS.items():
    for q, c in r: base[q] = ok(a, q, c)
    y = [base[q] for q, c in r if c]; n = [base[q] for q, c in r if not c]; print(f'  {s}: found {sum(y)}/{len(y)}, told {sum(n)}/{len(n)}')
allq = [(s, q, c) for s, r in SETS.items() for q, c in r if base[q]]
flat = [(n, w) for n, some in W.items() for w in some]
print('fifty ways out by lot, passes that fail of', len(allq))
for seed in range(1, 6):
    gone = set(random.Random(seed).sample(range(len(flat)), 50)); some = {n: [] for n in W}
    for k, (n, w) in enumerate(flat):
        if k not in gone: some[n].append(w)
    b = asker((some, SAYS)); bad = [q for _, q, c in allq if not ok(b, q, c)]; print('  seed', seed, len(bad), bad[:4])
for share in (.25, .5, .75, 1):
    rr = random.Random(9); some = {n: [w for w in v if rr.random() >= share] for n, v in W.items()}; b = asker((some, SAYS)); line = []
    for s, r in SETS.items():
        y = [ok(b, q, c) for q, c in r if c]; n = [ok(b, q, c) for q, c in r if not c]; line.append(f'{s} {sum(y)}/{len(y)} {sum(n)}/{len(n)}')
    print(f'{share:.0%} out by lot:', '; '.join(line))
print('the one nearest way out, each question alone:'); 
for s in ('held 1', 'held 2 tasks', 'held 2 own', 'third'):
    lost = n = 0
    for q, c in SETS[s]:
        if not base[q]: continue
        ws = set(A.words(q)); best = max(((lambda v: len(ws & set(v)) / (len(ws) * len(v)) ** .5 if v else 0)(set(A.words(w))), w) for w in (w for _, w in a.ways)); n += 1; lost += not ok(a, q, c, but=best[1])
    print(' ', s, lost, 'of', n, 'fail')
