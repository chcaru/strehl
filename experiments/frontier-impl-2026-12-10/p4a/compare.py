"""Lane p4a: the engine's window positions (p4a-windows-probe JSON) against the round's instrument
(rig/memberstack.py JSON), group by group, matched by the capture's group id.

  python compare.py <memberstack.json> <probe.json> [<probe.json> ...]

memberstack stores, per member, the shift (y, x) in photosites that registers the member onto member 1; the
engine's position is [x, y] with member k's photosite p + position seeing member 1's p, so position = -(x, y).
Prints per group the largest difference over members and axes, and the summary; also the witness's verdict
and what the gate does after the windows (windowed_gate) for groups the witness could not place.
"""
import collections
import json
import sys

ms = json.load(open(sys.argv[1]))
ref = {g['group']: g for g in ms['groups']}
rows = []
verdicts = collections.Counter()
after = collections.Counter()
unplaced = 0
for path in sys.argv[2:]:
    d = json.load(open(path))
    for g in d['groups']:
        r = ref.get(g['group'])
        w = g['windows']['members']
        failed = g['witness']['failed']
        reason = g['witness']['reason'] or 'pass'
        verdicts[reason.split(' by ')[0].split(' (')[0].split('[')[0][:60]] += 1
        if failed:
            if not all(m['accepted'] for m in w):
                unplaced += 1
                after['NOT placed by the windows: ' + reason[:40]] += 1
            else:
                after[(g['windowed_gate'] or '?').split(' by ')[0].split(' (')[0][:60]] += 1
        if r is None:
            continue
        worst, worst_ax = 0.0, None
        for k, (mine, theirs) in enumerate(zip(w, r['members'])):
            if theirs['median'] is None or mine['position'][0] is None:
                continue
            t = [-theirs['median'][1], -theirs['median'][0]]
            for a in range(2):
                dlt = abs(mine['position'][a] - t[a])
                if dlt > worst:
                    worst, worst_ax = dlt, (k + 2, 'xy'[a], mine['position'][a], t[a])
        rows.append((worst, g['group'], g['plane'], failed, worst_ax, [m['accepted'] for m in w],
                     [max(m['spread']) if m['spread'][0] is not None else None for m in w]))
rows.sort(reverse=True)
n = len(rows)
print('groups matched: %d' % n)
for lim in (0.02, 0.05, 0.1):
    print('  largest member difference under %.2f photosite: %d of %d' % (lim, sum(1 for r in rows if r[0] < lim), n))
print('  median of the largest difference: %.4f' % sorted(r[0] for r in rows)[n // 2])
print('  the 12 largest:')
for r in rows[:12]:
    print('   %.3f group %s plane %s witness-failed %s worst %s accepted %s spreads %s' % r)
fr = [r for r in rows if r[3]]
print('groups the witness could not place: %d; of them positions within 0.05 of the instrument: %d' % (
    len(fr), sum(1 for r in fr if r[0] < 0.05)))
print('witness verdicts:', dict(verdicts))
print('after the windows (groups the witness could not place):', dict(after))
