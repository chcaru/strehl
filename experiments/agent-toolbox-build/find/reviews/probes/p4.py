from lib import *
a = asker(); S = rows(P / 'reworded.txt'); n = 0
print('reworded:')
for q, c in S:
    f, names, s, o = answer(a, q); g = ok(a, q, c); n += g; print('  ', 'yes' if g else 'NO ', q, '->', names[:3] if f else 'nothing fits ' + o, s[:1])
print(n, 'of', len(S))
# bands
B = {}
for name, r in SETS.items():
    for q, c in r:
        f, names, s, o = answer(a, q)
        if not f: continue
        k = min(int(s[0] * 10), 6) / 10; b = B.setdefault(k, [0, 0, 0, 0]); b[0 if c and set(names[:3]) & set(c) else 1 if c else 2] += 1; b[3] += bool(c) and names[0] in c
print('first score from: right among three, wrong though a call exists, claimed though none, first is right'); [print('  ', k, B[k]) for k in sorted(B)]
new = {k: SETS[k] for k in ('held 1', 'held 2 tasks', 'held 2 own', 'third')}
one = [(q, c, *answer(a, q)) for r in new.values() for q, c in r if c]; named = [x for x in one if x[2]]
print('held and third with a call:', len(one), 'answered with no doubt', len(named), 'first name wrong', sum(x[3][0] not in x[1] for x in named), 'of these no right name in three', sum(not set(x[3][:3]) & set(x[1]) for x in named))
# how close is a wrong first to the right second
# one word of a call, four of another
W, _ = A.ways(); R = random.Random(4); solid = lambda n: [w for w in dict.fromkeys(re.findall('[a-z]+', ' '.join([CARDS[n][1].lower()] if False else W[n]))) if len(w) > 3 and w not in A.QUIET]
C = [n for n in CARDS]; t = {'four': 0, 'one': 0, 'other': 0, 'none': 0}; ex = []
for _ in range(200):
    x, y = R.sample(C, 2); way = R.choice([w for w in W[y] if len([v for v in w.split() if v.lower() not in A.QUIET]) >= 2] or W[y]); four = [v for v in way.split() if v.lower() not in A.FILLS][:4]; q = ' '.join([R.choice(solid(x)), *four]); f, names, s, o = answer(a, q)
    k = 'none' if not f else 'four' if names[0] == y else 'one' if names[0] == x else 'other'; t[k] += 1; ex.append((q, x, y, k, names[:3]))
print('one word of x and up to four of y, first named:', t); [print('  ', e) for e in ex[:8]]
