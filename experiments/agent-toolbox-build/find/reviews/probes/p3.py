from lib import *
a = asker(); print('near nones that got a call:')
for q, c in SETS['none 4']:
    f, n, s, o = answer(a, q)
    if f: print('  ', q, '->', n[:3], s[:1])
r = [(q, c) for s in ('held 1', 'held 2 tasks', 'held 2 own', 'third') for q, c in SETS[s] if c and ok(a, q, c)]
print(len(r)); 
for q, c in random.Random(20).sample(r, 20): print(q, '|', ' '.join(c))
