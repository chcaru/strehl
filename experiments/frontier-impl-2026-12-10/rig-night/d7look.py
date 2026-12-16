"""Lane rig, day 7: a first look (unreviewed) at checker replay journals, group by group.

    python d7look.py NAME=journal.jsonl [...]

Per run: one line per four-shot group in journal order (plane, tier, retake, the four member smear scores, flagged
members, verdict, witness pair shift magnitudes in px), then the first group's member scores against the median and
10th percentile of the run's other groups' member scores. A score under 1 means detail lost along one axis against
the other (the checker's smear measure).
"""
import json
import sys

import numpy as np

for arg in sys.argv[1:]:
    name, path = arg.split('=', 1)
    rows = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
    rows = [r for r in rows if r.get('members') == 4]
    print('== %s (%d groups)' % (name, len(rows)))
    allsc = []
    for i, r in enumerate(rows):
        sm = (r.get('smear') or {}).get('members') or []
        sc = [m['score'] for m in sm]
        fl = sum(bool(m['flagged']) for m in sm)
        sh = [float(np.hypot(*s)) for s in r.get('witness_pair_shift_px') or []]
        allsc.append(sc)
        print('  g%-3d plane %-3s %-9s retake=%-5s scores %s flagged %d %-6s shift %s' % (
            i + 1, r.get('plane'), r.get('tier'), r.get('retake'), ' '.join('%.3f' % s for s in sc), fl,
            r.get('verdict'), ' '.join('%.2f' % s for s in sh)))
    if len(allsc) > 1 and allsc[0]:
        rest = np.array([s for sc in allsc[1:] for s in sc])
        print('  first group %s ; others median %.3f p10 %.3f min %.3f' % (
            ' '.join('%.3f' % s for s in allsc[0]), np.median(rest), np.percentile(rest, 10), rest.min()))
