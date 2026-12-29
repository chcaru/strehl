"""Pass line B counted by a hand of its own: no code of taken.py or of the test. Also: the surest N, and half the kept list at a time."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.pop(0)
import glob, os
root = sys.argv[1]; sys.path.insert(0, root + '/scripts')
import bench
from bench import asked
H = sys.modules['bench.help']
ask = asked.Asked([(n, f'{s}, {m}', l) for k, n, s, m, l in H._cards() if k != 'word']).ask
rows = []
for f in sorted(glob.glob(root + '/experiments/agent-toolbox-build/find/*.txt')):
    n = os.path.basename(f)
    if not n.startswith(('build-', 'held-')): continue
    for line in open(f, encoding='utf-8'):
        if line.strip() and line[0] != '#':
            q, calls, *_ = line.rstrip('\n').split(' | ')
            c = calls.split()
            if all(x.startswith('shelf:') for x in c): continue
            c = [x for x in c if x != 'none' and not x.startswith('shelf:')]
            if c: rows.append((n[:-4], q, c))
got = []
for n, q, c in rows:
    how, _, calls = asked.read(ask(q))
    got.append((how, calls[0][0] if calls else 0, bool(calls) and calls[0][1] in c, n))
sure = [g for g in got if g[0] == 'sure']
print(root); print(f'sure: {sum(g[2] for g in sure)} right of {len(sure)} = {sum(g[2] for g in sure)/len(sure):.3f}; asked {len(rows)}; first right of all {sum(g[2] and g[0] in ("sure","doubt") for g in got)}')
top = sorted((g for g in got if g[0] in ('sure', 'doubt')), key=lambda g: -g[1])[:164]
print('the surest 164:', sum(g[2] for g in top))
for n in sorted({r[0] for r in rows}):
    s = [g for g in sure if g[3] == n]; print(f'  {n}: {sum(g[2] for g in s)} of {len(s)}')
for h in ('doubt', 'nothing', 'outside'): s = [g for g in got if g[0] == h]; print(' ', h, sum(g[2] for g in s), 'of', len(s))
