"""Review of lane frame-blur: the swap arms' plane choices for n2 (base) and n4 (other), from the lane's own member
scores (`frame-blur/results/members-a.jsonl.gz`, rule 2: s < 0.94 and anisotropy < 0.96), fixed before any render.

  python swap_choices.py <out dir>

Per plane, each capture's used group (its last complete group) is scored by its worst member's s.
- best:  the group with the higher worst-member score (a retake of every plane, keeping the better of the two);
- worst: the group with the lower worst-member score (the mirror; best minus worst is what the choice is worth);
- r1, r2: one of the two at random (seeds 1 and 2): the cost of mixing two captures, with no choice;
- r85: n2's group, replaced by n4's only where n2's worst member is under 0.85 and n4's is higher (the lane's retake
  limit, one retake, keeping the better);
- all2 / all4: every plane from n2 / from n4 (identity checks of the folder builder).
"""
import gzip
import json
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve()
MEM = HERE.parents[2] / 'frame-blur' / 'results' / 'members-a.jsonl.gz'
out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
rows = [json.loads(l) for l in gzip.open(MEM, 'rt')]


def used(tag):
    g = {}
    for r in rows:
        if r['tag'] == tag and r.get('tier', 'base') == 'base':
            g.setdefault(r['ordinal'], {}).setdefault(r['group'], []).append(r)
    res = {}
    for o, gs in g.items():
        complete = [k for k, v in gs.items() if len(v) == 4]
        k = complete[-1]
        res[o] = dict(group=k, worst=min(m['s'] for m in gs[k]),
                      flagged=sum(m['s'] < 0.94 and m['aniso'] < 0.96 for m in gs[k]))
    return res


a, b = used('n2'), used('n4')
ords = sorted(set(a) & set(b))
assert len(ords) == 32, len(ords)
ch = {
    'best': [o for o in ords if b[o]['worst'] > a[o]['worst']],
    'worst': [o for o in ords if b[o]['worst'] < a[o]['worst']],
    'r85': [o for o in ords if a[o]['worst'] < 0.85 and b[o]['worst'] > a[o]['worst']],
    'all2': [],
    'all4': ords,
}
for seed in (1, 2):
    rnd = random.Random(seed)
    ch['r%d' % seed] = [o for o in ords if rnd.random() < 0.5]
table = []
for o in ords:
    table.append('%2d  n2 worst %.3f flagged %d | n4 worst %.3f flagged %d' % (
        o, a[o]['worst'], a[o]['flagged'], b[o]['worst'], b[o]['flagged']))
summary = {}
for k, v in ch.items():
    (out / ('swap-%s.json' % k)).write_text(json.dumps({'other': v}))
    worst = [b[o]['worst'] if o in v else a[o]['worst'] for o in ords]
    flagged = [b[o]['flagged'] if o in v else a[o]['flagged'] for o in ords]
    summary[k] = dict(planes_from_n4=len(v), mean_worst=round(sum(worst) / 32, 4),
                      groups_with_flag=sum(f > 0 for f in flagged), members_flagged=sum(flagged),
                      groups_worst_under_085=sum(w < 0.85 for w in worst))
(out / 'swap-choices.txt').write_text('\n'.join(table) + '\n\n' + json.dumps(summary, indent=1) + '\n')
print(json.dumps(summary, indent=1))
