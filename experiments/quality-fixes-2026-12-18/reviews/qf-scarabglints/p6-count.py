from rv import *
a = {}
for l in open(R / 'answers.txt', encoding='utf-8'):
    n, _, t = l.strip().partition(': '); a[int(n)] = t
d = bench.judge(str(R / 'deck')); r = d.read(a, by='a fresh reader, Opus, told only how to read a deck', before=0); print(r)
for q in r.rows: print({k: v for k, v in q.items() if k not in ('planes', 'window', 'shot')})
