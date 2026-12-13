"""Lane frame-blur, round 11: flagged MEMBERS per judged plane, on every short stretch of every stored stack.

  python r11_members.py <out.json>

(Round 10's r10_short.py, counting each judged plane's flagged members, 0 to 4, instead of whether it has one.)

Per stack, each base four-shot plane's flag (a member with s < 0.94 and anisotropy < 0.96: rule 2), from:
- the checker replays (rule 2 as built): night 4's C7, item 4, F-on 1, F-on 2, and round 5's fourteen stacks;
- round 1 to 4's member files and slim rows (the lane's Python detector, which round 5 showed gives the built flags
  exactly on n4 and g), for the stacks no replay covers: B2, B3, B4, B6, the slides, night 3's out-of-focus runs,
  the four 16-plane library samples and thirteen library four-shot stacks of 9 to 12 groups.

Then, for each stack and each contiguous stretch (a prefix is what a capture stopped there is judged on; any other
stretch stands for a shorter capture like it): the rule as built (16 or more, half) and the proposed short-stack
rule (8 to 15 judged, three quarters). Printed: per stack the most flagged stretch of each length band and whether
either rule would speak; the flag sequences are written to <out.json> for the unit tests.
"""
import collections
import gzip
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import fb_detect as fd  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parents[2]
FB = HERE / 'frame-blur'
N4 = HERE / 'rig-night' / 'results' / 'night4'
R5 = FB / 'results' / 'r5' / 'journals'


def journal_flags(path):
    op = gzip.open if str(path).endswith('.gz') else open
    with op(path, 'rt') as f:
        lines = [json.loads(l) for l in f if l.strip()]
    last = collections.OrderedDict()
    for v in lines:
        if 'plane' in v and v.get('tier', 'base') == 'base':
            last[v['plane']] = v
    out = []
    for p in sorted(last):
        v = last[p]
        s = v.get('smear')
        if v.get('members') == 4 and isinstance(s, dict) and 'flagged' in s:
            out.append(sum(bool(m.get('flagged')) for m in s.get('members') or []))
    return out


def member_flags(members):
    groups = collections.OrderedDict()
    for m in sorted(members, key=lambda m: (m['ordinal'], m['member'])):
        if m.get('tier', 'base') != 'base':
            continue
        groups.setdefault(m['ordinal'], []).append(m)
    out = []
    for o, ms in groups.items():
        if len(ms) != 4 or any(m['s'] is None for m in ms):
            continue
        out.append(sum(m['s'] < 0.94 and m['aniso'] < 0.96 for m in ms))
    return out


def rows_flags(rows):
    groups = collections.OrderedDict()
    for r in rows:
        groups.setdefault((r['stack'], r['ordinal'], r['group']), []).append(r)
    out = collections.OrderedDict()
    for (stack, ordinal, group), mem in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        if len(mem) != 4:
            continue
        mem.sort(key=lambda r: r['member'])
        d = fd.detector(mem, 'sec')
        if d is None:
            continue
        out.setdefault(stack, []).append(sum(s < 0.94 and a < 0.96 for s, a in zip(d['s'], d['aniso'])))
    return out


KIND = {}
FLAGS = collections.OrderedDict()
for tag, path, kind in [('C7', N4 / 'replay-still-C7' / 'journal.jsonl', 'still'),
                        ('item 4', N4 / 'replay-item4-underload' / 'journal.jsonl', 'still (mild y)'),
                        ('F-on 1', N4 / 'replay-shaken-Fon1' / 'journal.jsonl', 'shaken'),
                        ('F-on 2', N4 / 'replay-shaken-Fon2' / 'journal.jsonl', 'shaken')] + \
        [(t, R5 / ('%s.jsonl.gz' % t), k) for t, k in [
            ('n1', 'still'), ('n2', 'shaken'), ('n3', 'shaken'), ('n4', 'shaken'), ('held', 'still'),
            ('furn', 'furnace, alike'), ('dense2', 'still'), ('product', 'still'), ('B1', 'still'), ('B5', 'still'),
            ('B7', 'still'), ('nstack2', 'still to plane 25'), ('g', 'unknown'), ('nstack1', 'furnace, alike')]]:
    FLAGS[tag] = journal_flags(path)
    KIND[tag] = kind
r2 = [json.loads(l) for f in ('r2/members-r2a', 'r2/members-r2b') for l in gzip.open(FB / 'results' / (f + '.jsonl.gz'), 'rt')]
for tag in ('slide1', 'slide2', 'n3a-2b', 'n3a-4', 'n3a-5', 'butterfly', 'gscarab', 'scarab-old', 'weevil'):
    FLAGS[tag] = member_flags([m for m in r2 if m['tag'] == tag])
    KIND[tag] = 'still (slide)' if tag.startswith('slide') else 'out of focus' if tag.startswith('n3a') else 'library'
rows3 = fd.load([str(FB / 'results' / 'r3' / 'rows-r3-slim.jsonl.gz')])
for tag in ('B2', 'B3', 'B4', 'B6'):
    got = rows_flags([r for r in rows3 if r['tag'] == tag])
    FLAGS[tag] = next(iter(got.values()), [])
    KIND[tag] = 'still'
rows4 = fd.load([str(FB / 'results' / 'r4' / 'rows-r4lib-slim.jsonl.gz')])
for stack, f in rows_flags(rows4).items():
    FLAGS['lib ' + stack[6:]] = f
    KIND['lib ' + stack[6:]] = 'library'


SHAKEN = ('F-on 1', 'F-on 2', 'n2', 'n3', 'n4')
OTHER = ('g', 'furn', 'nstack1', 'nstack2')
cons = lambda f: [x > 0 for x in f]
print('per window length k (8 to 15): shaken stacks\' fewest flagged members; still stacks\' most (and which)')
rows = []
for k in range(8, 16):
    sh = min(((sum(f[i:i + k]), t, i + 1) for t, f in FLAGS.items() if t in SHAKEN for i in range(len(f) - k + 1)),
             default=None)
    st = max(((sum(f[i:i + k]), t, i + 1) for t, f in FLAGS.items() if t not in SHAKEN + OTHER
              for i in range(len(f) - k + 1)), default=None)
    ot = max(((sum(f[i:i + k]), t, i + 1) for t, f in FLAGS.items() if t in OTHER for i in range(len(f) - k + 1)),
             default=None)
    rows.append((k, sh, st, ot))
    print('   k %2d (%2d members): shaken fewest %s; still most %s; unknown/alike most %s' % (k, 4 * k, sh, st, ot))
print('candidate lines, flagged members >= ceil(r * 4k):')
import math
for r in (0.15, 0.175, 0.2, 0.225, 0.25):
    room_low = min(math.ceil(r * 4 * k) - st[0] for k, sh, st, ot in rows)
    room_high = min(sh[0] - math.ceil(r * 4 * k) for k, sh, st, ot in rows)
    speaks_other = [(k, ot) for k, sh, st, ot in rows if ot[0] >= math.ceil(r * 4 * k)]
    print('   r %.3f: line at 8 planes %d of 32; room below (still) %d, above (shaken) %d members (worst over k); '
          'unknown/alike windows speaking: %s' % (r, math.ceil(r * 32), room_low, room_high, speaks_other[:3]))
json.dump({t: f for t, f in FLAGS.items()}, open(sys.argv[1], 'w'))
