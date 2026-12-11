"""Summarise integ_stilld_plant's PLANT lines: per colour/grey, member and axis, each estimator's error against the
planted truth and the share within twice its stated error.

    python -I plant_summary.py <log>
"""
import re
import sys
from collections import defaultdict

pat = re.compile(r'^PLANT (\S+) (colour|grey) (\S+) m(\d) truth \(([-+.\d]+), ([-+.\d]+)\) \| engine err \(([-+.\d]+), '
                 r'([-+.\d]+)\) sigma \(([.\dNa]+), ([.\dNa]+)\) (.*?) \| calibration (?:before )?err \(([-+.\dNa]+), ([-+.\dNa]+)\) '
                 r'stated \(([.\dNa]+), ([.\dNa]+)\) windows (\d+)')
rows = []
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    m = pat.match(line.strip())
    if m:
        rows.append(m.groups())
print('plants', len(rows))
g = defaultdict(list)
for r in rows:
    frame, kind, setname, k = r[0], r[1], r[2], int(r[3])
    for ax, a in (('x', 0), ('y', 1)):
        g[(kind, k, ax)].append(dict(
            set=setname, frame=frame,
            ee=float(r[6 + a]), es=float(r[8 + a]), acc=r[10],
            ce=float(r[11 + a]), cs=float(r[13 + a])))
print('%-6s %-3s %-2s | %-44s | %s' % ('kind', 'm', 'ax', 'engine: mean err, largest |err|, within 2 sigma',
                                       'calibration: mean err, largest |err|, within 2 stated'))
for key in sorted(g):
    v = g[key]
    n = len(v)
    em = sum(x['ee'] for x in v) / n
    ex = max(abs(x['ee']) for x in v)
    ew = sum(1 for x in v if abs(x['ee']) <= 2 * x['es'])
    cm = sum(x['ce'] for x in v) / n
    cx = max(abs(x['ce']) for x in v)
    cw = sum(1 for x in v if abs(x['ce']) <= 2 * x['cs'])
    print('%-6s m%-2d %-2s | %+.4f  %.4f  %2d of %2d                       | %+.4f  %.4f  %2d of %2d' % (
        key[0], key[1], key[2], em, ex, ew, n, cm, cx, cw, n))
st = [x for key, v in g.items() if key[0] == 'colour' for x in v if x['set'] == 'stillD']
print()
print('stillD positions, colour, per frame:')
for key in sorted(g):
    if key[0] != 'colour':
        continue
    for x in g[key]:
        if x['set'] == 'stillD':
            print('  m%d %s %s engine %+.4f (sigma %.4f, %s) calibration %+.4f (stated %.4f); calibration minus engine %+.4f' % (
                key[1], key[2], x['frame'], x['ee'], x['es'], x['acc'], x['ce'], x['cs'], x['ce'] - x['ee']))
