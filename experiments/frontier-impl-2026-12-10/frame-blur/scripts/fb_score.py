"""Lane frame-blur: the detector judged against the reviewer's measure and the records.

  python fb_score.py <members.jsonl> [...] --tau <tau> [--calib tag,tag] [--key s|sF|s1]

Prints, per tag: members, members with a verdict, flagged share, and against the reviewer's measure (where it
exists): caught share of members under 0.90 and under 0.80, false alarms among members at or over 0.95, and the
axis of the flagged members (x, 45, y, 135 = the sector that lost most).
"""
import collections
import json
import sys

import numpy as np

AX = ['x', '45', 'y', '135']
args = sys.argv[1:]
tau = float(args[args.index('--tau') + 1])
key = args[args.index('--key') + 1] if '--key' in args else 's'
ta = float(args[args.index('--tau-a') + 1]) if '--tau-a' in args else 9.0
files = [a for a in args if a.endswith('.jsonl')]
rows = []
for p in files:
    rows += [json.loads(l) for l in open(p)]
by = collections.OrderedDict()
for r in rows:
    t = r['tag']
    if t.startswith('nctl'):
        t = 'nctl p15-19' if 15 <= int(t.split(':')[2]) <= 19 else 'nctl'
    elif t.startswith('nfurn'):
        t = 'nfurn ' + t.split(':')[1]
    by.setdefault(t + ('' if r.get('tier', 'base') == 'base' else '/' + r['tier']), []).append(r)
print('detector %s, tau %.3f, anisotropy under %.3f' % (key, tau, ta))
print('%-14s %5s %5s %7s | %-24s | %-24s | %-18s | %s' % ('tag', 'n', 'verd', 'flagged', 'rev<0.90 caught', 'rev<0.80 caught',
                                                         'false (rev>=0.95)', 'axis of flagged'))
allv = []
for t, rs in by.items():
    v = [r for r in rs if r.get(key) is not None]
    for r in v:
        r['flag'] = r[key] < tau and (r.get('aniso') if r.get('aniso') is not None else 0) < ta
    fl = [r for r in v if r['flag']]
    rv = [r for r in v if r.get('rev') is not None]
    def caught(lim):
        pos = [r for r in rv if r['rev'] < lim]
        return '%d/%d' % (sum(r['flag'] for r in pos), len(pos)) if pos else '-'
    neg = [r for r in rv if r['rev'] >= 0.95]
    fa = '%d/%d' % (sum(r['flag'] for r in neg), len(neg)) if neg else '-'
    ax = collections.Counter(AX[r['axis' if key != 'sF' else 'axisF']] for r in fl) if key != 's1' else {}
    print('%-14s %5d %5d %7s | %-24s | %-24s | %-18s | %s' % (t, len(rs), len(v), '%d (%.2f)' % (len(fl), len(fl) / max(1, len(v))),
                                                         caught(0.90), caught(0.80), fa, dict(ax)))
