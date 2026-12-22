"""Review, delta: is a slow colour change the lamp's (the same in every block) or the scene's (other blocks, other change)?

python -I colour-where.py   Reads the block sums (.f32) of round 1's dumps. For each capture and colour: the red/green (blue/green)
log ratio of each block between planes p and p + 16, its median and its spread (interquartile) over the blocks, for the
plane pair whose median is largest; and the same among captures whose lens stood still.
"""
import json, pathlib, sys
import numpy as np
for title, pick in (('lens moving', 0), ('lens still', 1)):
    print(title)
    out = []
    for d in ('dump', 'dumpd', 'dump4'):
        for s in map(json.loads, open(f'{d}/summary.jsonl', encoding='utf-8')):
            k = s['key']
            L = [json.loads(x) for x in open(f'{d}/{k}.jsonl', encoding='utf-8')]
            a = np.fromfile(f'{d}/{k}.f32', dtype=np.float32)
            n = a.size // len(L)
            a = a.reshape(len(L), -1, 5)
            first = {}
            for i, f in enumerate(L):
                if f.get('used') and f['member'] == 1 and f.get('tier') in (None, 'base'):
                    first[f['plane']] = (i, f['shutter'], f.get('target'))
            t = {v[2] for v in first.values()}
            if (len(t) == 1) != bool(pick) or s['words'] or len(first) < (8 if pick else 30):
                continue
            dist = 4 if pick else 16
            for c, name in ((0, 'red'), (3, 'blue')):
                best = None
                for p, (i, sh, _) in first.items():
                    j = first.get(p + dist)
                    if not j or j[1] != sh:
                        continue
                    A, B = a[i, :, :4] / L[i]['samples'], a[j[0], :, :4] / L[i]['samples']
                    ok = (A.min(1) > 40) & (B.min(1) > 40) & (a[i, :, 4] == 0) & (a[j[0], :, 4] == 0)
                    if ok.sum() < 200:
                        continue
                    r = lambda x: np.log(x[ok, c]) - np.log((x[ok, 1] + x[ok, 2]) / 2)
                    v = r(B) - r(A)
                    q = np.percentile(v, [25, 50, 75]) * 100
                    if best is None or abs(q[1]) > abs(best[1]):
                        best = (p, q[1], q[2] - q[0], int(ok.sum()))
                if best:
                    out.append((abs(best[1]), f'  {k:<34} {name:<5} planes {best[0]} to {best[0] + dist}: median {best[1]:+.2f} %, spread between blocks {best[2]:.2f} %, {best[3]} blocks'))
    for o in sorted(out, reverse=True)[:16]:
        print(o[1])
