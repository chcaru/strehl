from lib import *
a = asker(); S = {k: SETS[k] for k in SETS}
print('outside, yet a tool of the shelf shares two words, and the answer says none does:')
W, SAYS = A.ways(); n = m = 0
for q in [q for r in S.values() for q, _ in r] + [w for n_ in SAYS for w in W[n_]][::6]:
    o = answer(a, q)[3]
    if o:
        m += 1
        if H._shelf(q)[1]: n += 1; n <= 6 and print('  ', q, '|', o)
print('  ', n, 'of', m)
L = {}
for k in ('held 1', 'held 2 tasks', 'held 2 own', 'third'):
    for q, c in S[k]:
        if c:
            f, names, s, o = answer(a, q); b = L.setdefault('over 14 words' if len(q.split()) > 14 else '14 and under', [0, 0, 0]); b[0 if f and set(names[:3]) & set(c) else 1 if not f else 2] += 1
print('found, told nothing, wrong:', L)
print('told outside or too weak though a call exists:', [(q, answer(a, q)[3] or 'weak', answer(a, q)[1][:3], answer(a, q)[2][:1]) for k in ('build', 'kept', 'held 1', 'held 2 tasks', 'held 2 own', 'third') for q, c in S[k] if c and not answer(a, q)[0]])
print('what a trial of two thresholds would do (right / wrong-or-claimed that would be told with doubt)')
def split(q):
    return [q] + [p for p in re.split(r'[,?.;]| and | but ', q) if len(p.split()) > 2]
def ok2(q, c):
    best = max((answer(a, p) for p in split(q)), key=lambda t: (t[0], t[2][:1])); return (best[0] and bool(set(best[1][:3]) & set(c))) if c else not answer(a, q)[0]
for k in S: y = [(ok(a, q, c), ok2(q, c)) for q, c in S[k] if c]; y and print('  split at commas', k, 'found', sum(b for b, _ in y), '->', sum(b for _, b in y), 'of', len(y))
