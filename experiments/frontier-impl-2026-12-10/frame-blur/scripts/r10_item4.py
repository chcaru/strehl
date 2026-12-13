"""Lane frame-blur, round 10: what are item 4's 11 flagged planes, and how safe is "half flagged" over the stored
still stacks?

  python r10_item4.py

Read only: the rig lane's checker replays of night 4, item 4's capture records (`events.jsonl`, frames deleted),
the thermostat log, and this lane's round 5 replays of earlier stacks. Per stack, per plane: the weakest member's
score, anisotropy and axis (rule 2's own numbers). Printed:
1. item 4 plane by plane, with its capture time against the furnace's running periods;
2. per stack: planes, flagged, the median weakest-member score, the share of planes whose weakest member lost detail
   along y, and the axis of the flagged members;
3. the margin of the "half" rule: the largest flagged share of every still stack, and of every contiguous run of 16
   or more planes in it (what a capture stopped there, or a shorter capture like it, would have been judged on).
"""
import collections
import datetime
import gzip
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parents[2]
N4 = HERE / 'rig-night' / 'results' / 'night4'
R5 = HERE / 'frame-blur' / 'results' / 'r5' / 'journals'
ITEM4 = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night4/item4-records/events.jsonl')


def journal(path):
    op = gzip.open if str(path).endswith('.gz') else open
    with op(path, 'rt') as f:
        lines = [json.loads(l) for l in f if l.strip()]
    last = collections.OrderedDict()
    for v in lines:
        if 'plane' in v and v.get('tier', 'base') == 'base':
            last[v['plane']] = v
    return [last[p] for p in sorted(last)]


def judged(lines):
    return [v for v in lines if v.get('members') == 4 and isinstance(v.get('smear'), dict)
            and 'flagged' in v['smear']]


def weakest(v):
    m = v['smear']['members']
    return min(m, key=lambda x: x['score'])


def local(ms):
    return datetime.datetime.fromtimestamp(ms / 1000).strftime('%H:%M:%S')


print('== 1. item 4, plane by plane')
lines = judged(journal(N4 / 'replay-item4-underload' / 'journal.jsonl'))
times = {}
if ITEM4.exists():
    for e in (json.loads(l) for l in ITEM4.open() if l.strip()):
        if e.get('event') in ('capture_complete', 'capture_buffered'):
            for f in e['data'].get('response', {}).get('files', []) or []:
                times.setdefault(f.get('group_id'), e['unix_ms'])
therm = [json.loads(l) for l in (N4 / 'thermostat.jsonl').open() if l.strip()]
print('   thermostat rows: %d; keys %s' % (len(therm), sorted(therm[0].keys())[:12]))
for v in lines:
    w = weakest(v)
    fl = [i + 1 for i, m in enumerate(v['smear']['members']) if m['flagged']]
    t = times.get(v['group_id'])
    print('   plane %2d focus %d %s flagged members %-6s weakest %.3f aniso %.3f axis %-3s  check %-5s  at %s' % (
        v['plane'], v['target'], 'F' if v['smear']['flagged'] else '.', fl, w['score'], w['anisotropy'], w['axis'],
        v['verdict'], local(t) if t else '?'))

print('== 2. per stack: the weakest member of each judged plane')
STILL = [('C7', N4 / 'replay-still-C7' / 'journal.jsonl'), ('item 4', N4 / 'replay-item4-underload' / 'journal.jsonl')] + \
    [(t, R5 / ('%s.jsonl.gz' % t)) for t in ('n1', 'held', 'dense2', 'product', 'B1', 'B5', 'B7', 'g', 'nstack2')]
SHAKEN = [('F-on 1', N4 / 'replay-shaken-Fon1' / 'journal.jsonl'), ('F-on 2', N4 / 'replay-shaken-Fon2' / 'journal.jsonl')] + \
    [(t, R5 / ('%s.jsonl.gz' % t)) for t in ('n2', 'n3', 'n4', 'furn', 'nstack1')]
print('   %-8s %-7s %6s %7s %7s %8s %8s %-30s' % ('stack', 'kind', 'judged', 'flagged', 'share', 'weakest', 'y share',
                                               'flagged members by axis'))
for kind, group in (('still', STILL), ('shaken', SHAKEN)):
    for tag, path in group:
        ls = judged(journal(path))
        ws = sorted(weakest(v)['score'] for v in ls)
        ys = sum(weakest(v)['axis'] == 'y' for v in ls)
        axes = collections.Counter(m['axis'] for v in ls for m in v['smear']['members'] if m['flagged'])
        f = sum(bool(v['smear']['flagged']) for v in ls)
        print('   %-8s %-7s %6d %7d %7.3f %8.3f %8.2f %s' % (tag, kind, len(ls), f, f / len(ls), ws[len(ws) // 2],
                                                         ys / len(ls), dict(axes)))

print('== 3. the "half" rule\'s margin on the still stacks')
worst = []
for tag, path in STILL:
    f = [bool(v['smear']['flagged']) for v in judged(journal(path))]
    n = len(f)
    runs = [(sum(f[i:i + k]) / k, k, i + 1) for k in range(16, n + 1) for i in range(n - k + 1)]
    top = max(runs) if runs else None
    pref = max(((sum(f[:k]) / k, k) for k in range(16, n + 1)), default=None)
    worst.append((tag, n, sum(f) / n, top, pref))
    print('   %-8s %2d planes: whole %.3f; worst run of 16 or more %s; worst prefix of 16 or more %s' % (
        tag, n, sum(f) / n, '%.3f (%d planes from %d)' % top if top else '-', '%.3f (%d)' % pref if pref else '-'))
