"""The one reader's answers on the second deck, F against N, counted once. A card not in answers8.txt was answered 'alike'."""
from rv import *
a = {k: 'alike' for k in range(1, 41)}
for l in open(R / 'answers8.txt', encoding='utf-8'):
    n, _, t = l.strip().partition(': '); a[int(n)] = t
d = bench.judge(str(R / 'deck8')); r = d.read(a, by='a fresh reader, Opus, told only how to read a deck', before=0); print(r)
for q in r.rows: print({k: v for k, v in q.items() if k not in ('planes', 'window', 'shot')})
