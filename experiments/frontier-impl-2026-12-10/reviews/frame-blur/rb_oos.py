"""Review of lane frame-blur: the lane's detector, unchanged (fb_detect.detector on the lane's measure, rule 2:
s < 0.94 and anisotropy < 0.96), on stacks the lane did not use.

  python rb_oos.py <measure dir> <tag> [...]

Per stack: members with a verdict, flagged, axis of the flagged, groups with no verdict; the flagged members listed
with plane, member, s, anisotropy and axis.
"""
import collections
import gzip
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'frame-blur' / 'scripts'))
import fb_detect  # noqa: E402

AX = ['x', '45', 'y', '135']
mdir = pathlib.Path(sys.argv[1])
tot = collections.Counter()
for tag in sys.argv[2:]:
    rows = [json.loads(l) for l in gzip.open(mdir / ('rows-%s.jsonl.gz' % tag), 'rt')]
    g = fb_detect.groups_of(rows)
    n = nv = nf = noverd = 0
    axes = collections.Counter()
    tiers = collections.Counter()
    flagged = []
    s_all = []
    for k, mem in g.items():
        if len(mem) < 2:
            continue
        d = fb_detect.detector(mem, 'sec')
        n += len(mem)
        if d is None:
            noverd += 1
            continue
        for i, m in enumerate(mem):
            nv += 1
            s_all.append(d['s'][i])
            if d['s'][i] < 0.94 and d['aniso'][i] < 0.96:
                nf += 1
                axes[AX[d['axis'][i]]] += 1
                tiers[m.get('tier', 'base')] += 1
                flagged.append((m['ordinal'], m['member'], m.get('tier', 'base'), round(d['s'][i], 3),
                                round(d['aniso'][i], 3), AX[d['axis'][i]], d['tiles']))
    s_all.sort()
    print('%-8s %s: members %d, with a verdict %d, groups without %d, flagged %d (%.1f per thousand), axes %s, '
          'tiers %s, lowest s %s' % (tag, rows[0]['stack'], n, nv, noverd, nf, 1000.0 * nf / max(nv, 1), dict(axes),
                                     dict(tiers), [round(v, 3) for v in s_all[:3]]))
    for f in flagged:
        print('    plane %d member %d %s: s %.3f aniso %.3f axis %s tiles %d' % f)
    tot['n'] += nv
    tot['f'] += nf
print('total: %d members with a verdict, %d flagged (%.1f per thousand)' % (tot['n'], tot['f'],
                                                                             1000.0 * tot['f'] / max(tot['n'], 1)))
