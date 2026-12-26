"""The table of the record, from data/figures.json, log/finfig.log and the scored answers."""
import json, re, pathlib
P = pathlib.Path(__file__).resolve().parent.parent; F = json.loads((P / 'data/figures.json').read_text()); K = json.loads((P / 'home/blind-key.json').read_text()); A = json.loads((P / 'data/blind/answers.json').read_text())
B = {k: {'=': 'same', 'L': a, 'R': b}[A[str(i)]] for i, (k, a, b, t) in enumerate(K, 1) if t == 'pair'}; N = {'same': 'same', 'mine': 'nearer', 'cure': 'farther'}
G = {m[1]: (m[2], m[3]) for m in re.finditer(r'^\w+ (\d+-\d+) floor .*?cure (\S+) mine (\S+)', (P / 'log/finfig.log').read_text(), re.M)}
T = lambda v: '%.2f / %.2f' % tuple(v)
print('| Place | Window | Planes | Judge | Merge: cure | Merge: near planes, judge left out | Finished: cure | Finished: near planes | Blind |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- |')
for q in sorted(F, key=lambda q: not q['six']):
    k = f"{q['x']}-{q['y']}"; print('|', f"{q['x']}, {q['y']}" + (' *' if q['six'] else ''), '|', q['window'], '|', '%d to %d' % tuple(q['range']), '|', q['judge'], '|', T(q['cure']), '|', T(q['held']) + (' MENDED' if q['mended'] else ' WORSE' if q['worse'] else ''), '|', *G[k][0].replace('/', ' / ').split('|'), '|', G[k][1].replace('/', ' / '), '|', N[B[k]], '|')
