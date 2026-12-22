"""qf-hotsites: which mapped sites show in the finished picture, from lines.py's output.

    python seen.py <lines.json>

A site shows when its path beats all 24 decoys (chance 1 in 25) and stands at least 0.1 nits over them at the 90th
percentile of its planes. The switched-on file read the same way is the control: what it still counts is chance or real
light. `net` is off less on."""
import json
import sys

S = json.load(open(sys.argv[1]))
for name in ('full', 'web'):
    print(name, '(sites with a path in the frame; off shows, on shows, median and largest off-less-on at p90, nits)')
    for lo, hi in ((0, 10), (10, 12), (12, 15), (15, 20), (20, 30), (30, 50), (50, 80), (80, 1e9)):
        for where in ('ground', 'animal'):
            q = [(s[name + '_off'], s[name + '_on']) for s in S if lo <= s['mapped'] < hi and s[name + '_off'] and s[name + '_on']
                 and (s[name + '_on']['around'] < .02) == (where == 'ground')]
            if q:
                show = lambda r: r['beats'] == r['of'] and r['p90'] - r['decoy90'] >= .1          # noqa: E731
                d = sorted(a['p90'] - b['p90'] for a, b in q)
                print('  %4g-%-5g DN %s: %4d | %3d %3d | %.3f %.3f' % (lo, hi, where, len(q), sum(show(a) for a, _ in q),
                                                                   sum(show(b) for _, b in q), d[len(d) // 2], d[-1]))
