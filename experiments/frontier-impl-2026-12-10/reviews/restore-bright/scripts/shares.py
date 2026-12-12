"""Reviewer of restore-bright: the planned and spare tiles of each plan report, by share of confident cells.

  python -I shares.py <plan-report.json> ...
"""
import json
import sys

for path in sys.argv[1:]:
    r = json.load(open(path))
    base = r['clip_fraction']
    tiles = r['tiles']
    planned = [t for t in tiles if t['planned'] is not None]
    spare = [t for t in tiles if t['spare'] is not None]
    hot = lambda t: t['over_clip'] > 0
    print('==', path.split('/')[-1], 'grid', len(tiles), 'planned', len(planned), 'spares', len(spare))
    for name, group in (('planned', planned), ('spare', spare)):
        rows = sorted(group, key=lambda t: -t['share'])
        clear = [t for t in rows if not hot(t)]
        print('  %s: %d, clear %d' % (name, len(rows), len(clear)))
        print('   clear shares:', ' '.join('%.2f' % t['share'] for t in clear))
        print('   clear focus :', ' '.join('%.1f' % t['focus'] for t in clear))
        print('   clear xy    :', ' '.join('%d,%d' % (t['x0'], t['y0']) for t in clear))
        print('   hot shares  :', ' '.join('%.2f' % t['share'] for t in rows if hot(t)))
    if spare:
        cs = sorted(t['share'] for t in spare if not hot(t))
        n = len(cs)
        print('  clear spares share: min %.3f median %.3f max %.3f; under 0.25: %d; under 0.5: %d' % (
            cs[0], cs[n // 2], cs[-1], sum(s < 0.25 for s in cs), sum(s < 0.5 for s in cs)))
