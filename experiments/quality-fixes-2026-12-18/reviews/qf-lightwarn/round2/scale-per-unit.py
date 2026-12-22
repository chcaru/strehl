"""Review, delta: the frame's scale change per 300 lens units, from kept warp maps and the lens positions of the same planes.
python -I scale-per-unit.py <warpmap> <follow journal>   (pairs; the journal's `target`, one kept group a plane)"""
import json, re, sys
for m, j in zip(sys.argv[1::2], sys.argv[2::2]):
    t = {}
    for l in map(json.loads, open(j, encoding='utf-8')):
        if l.get('tier') in (None, 'base') and l.get('target') is not None: t[l['plane']] = l['target']
    pos = [t[p] for p in sorted(t)]
    g = {int(x[1]): float(x[2]) for x in re.finditer(r'^(\d+) placed .*# g=(\S+)', open(m).read(), re.M)}
    n = int(re.search(r'^frames (\d+)', open(m).read(), re.M)[1])
    print(m.replace('\\', '/').split('/')[-1], 'frames', n, 'planes', len(pos))
    if n != len(pos): continue
    i, k = min(g), max(g)
    per = (g[k] - g[i]) / (pos[k] - pos[i])
    step = (pos[k] - pos[i]) / (k - i)
    print(f'  units {pos[i]}..{pos[k]} (step {step:.1f}), scale {100*g[i]:+.3f} % to {100*g[k]:+.3f} %: {100*300*per:+.3f} % per 300 units; over 16 planes {100*16*step*per:+.3f} %')
