"""Lane frame-blur: the drop lists for the picture arms, from the detector's member scores.

  python fb_arms.py <members.jsonl> <tag> <out dir>

Writes <out dir>/<tag>-<arm>.json for prep_drop.py. Only the group each plane uses (its last group) is considered.
Arms:
- `id`: nothing left out (the prep path's identity check).
- `m94`: members with s < 0.94 left out, at least two kept (the two highest s), so the group is rebuilt from its
  sharpest members.
- `m85`: the same with s < 0.85 (deep smears only).
- `p`: planes whose group has two or more members under 0.94 left out.
- `z`: placebo for m94: the same number of members left out of each group, chosen at random (seed 7).
"""
import collections
import json
import pathlib
import random
import sys

rows = [json.loads(l) for l in open(sys.argv[1])]
tag, out = sys.argv[2], pathlib.Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
groups = collections.OrderedDict()
for r in rows:
    if r['tag'] == tag and r.get('tier', 'base') == 'base':
        groups.setdefault(r['ordinal'], collections.OrderedDict()).setdefault(r['group'], []).append(r)
used = {o: list(gs.values())[-1] for o, gs in groups.items()}


def members_below(tau):
    drop = []
    for o, mem in used.items():
        mem = sorted(mem, key=lambda r: -r['s'])
        low = [r for r in mem[2:] if r['s'] < tau]
        drop += [[o, r['group'], r['member']] for r in low]
    return drop


def keep_one_complete(drop):
    # the engine refuses a remosaic stack with no complete four-shot group (pixel-shift-cmd.rs, StackGroups::discover):
    # if every group lost a member, the group whose dropped members are the least smeared is kept whole
    hit = {d[0] for d in drop}
    if len(hit) < len(used):
        return drop, None
    s = {(r['ordinal'], r['member']): r['s'] for mem in used.values() for r in mem}
    worst = {o: min(s[(o, d[2])] for d in drop if d[0] == o) for o in hit}
    o = max(worst, key=worst.get)
    return [d for d in drop if d[0] != o], o


rng = random.Random(7)
m94 = members_below(0.94)
count = collections.Counter(d[0] for d in m94)
z = []
for o, mem in used.items():
    for r in rng.sample(mem, count.get(o, 0)):
        z.append([o, r['group'], r['member']])
p = [o for o, mem in used.items() if sum(r['s'] < 0.94 for r in mem) >= 2]
m94, k94 = keep_one_complete(m94)
m85, k85 = keep_one_complete(members_below(0.85))
z, kz = keep_one_complete(z)
arms = {'id': {}, 'm94': {'members': m94, 'kept_whole': k94}, 'm85': {'members': m85, 'kept_whole': k85},
        'p': {'planes': p}, 'z': {'members': z, 'kept_whole': kz}}
for a, spec in arms.items():
    (out / ('%s-%s.json' % (tag, a))).write_text(json.dumps(spec))
    print(tag, a, 'members', len(spec.get('members', [])), 'planes', len(spec.get('planes', [])),
          'of', len(used), 'groups')
