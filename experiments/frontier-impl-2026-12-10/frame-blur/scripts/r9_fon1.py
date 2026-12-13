"""Lane frame-blur, round 9: why the report was silent on rig night 4's F-on 1, and what gate would have spoken.

  python r9_fon1.py

Inputs, all read only and on disk:
- the checker replays of night 4 (rig lane, `rig-night/results/night4/replay-*/journal.jsonl`): per group the
  report's own flags (rule 2) and the four-shot check's fields (verdict, reason, structure, witness pair shift);
- the rig lane's per-frame rows (`reviews/frame-blur/results/night4/lane-rows/*.json`): per frame the reviewer's
  absolute Qa against C7's first group and the in-group Qg (the review's measure M, not rule 2), for every block,
  including the blocks whose frames were deleted;
- this lane's round 5 replays of fourteen earlier stacks (`frame-blur/results/r5/journals/*.jsonl.gz`).

Printed:
1. F-on 1 as the report saw it: planes judged and flagged, members flagged, scores, the rule that kept it silent.
2. The same groups through the rows: absolute Qa against in-group Qg per member (does a member stand out against
   its group's sharpest, or are the four alike?).
3. Candidate gates on every block and stack: (a) today's (16 planes, half); (b) the floor lowered to 8 planes with
   three quarters of them flagged below 16; (c) the four-shot check's own motion refusals (groups refused for
   "witness tiles disagree" or "a shot slipped", which the check already computes). Blocks without a replay are
   scored by a proxy (a group counts as flagged when any member's Qg is under 0.978, the review's M), checked first
   against rule 2 where both exist.
4. The largest share of flagged groups in any eight consecutive planes of every still stack (the false-alarm risk of
   (b) on short stacks), and the binomial tails.
"""
import collections
import gzip
import json
import math
import pathlib

HERE = pathlib.Path(__file__).resolve().parents[2]
REPLAYS = HERE / 'rig-night' / 'results' / 'night4'
ROWS = HERE / 'reviews' / 'frame-blur' / 'results' / 'night4' / 'lane-rows'
R5 = HERE / 'frame-blur' / 'results' / 'r5' / 'journals'


def journal(path):
    op = gzip.open if str(path).endswith('.gz') else open
    with op(path, 'rt') as f:
        lines = [json.loads(l) for l in f if l.strip()]
    last = collections.OrderedDict()
    for v in lines:
        if 'plane' in v and v.get('tier', 'base') == 'base':
            last[v['plane']] = v
    return [last[p] for p in sorted(last)]


def flags(lines):
    out = []
    for v in lines:
        s = v.get('smear')
        if v.get('members') == 4 and isinstance(s, dict) and 'flagged' in s:
            out.append(bool(s['flagged']))
    return out


def motion_refused(lines):
    n = 0
    for v in lines:
        r = v.get('reason') or ''
        if 'disagree locally' in r or 'slipped by a whole photosite' in r:
            n += 1
    return n


def gate_a(f):
    return len(f) >= 16 and 2 * sum(f) >= len(f)


def gate_b(f):
    if len(f) >= 16:
        return 2 * sum(f) >= len(f)
    return len(f) >= 8 and 4 * sum(f) >= 3 * len(f)


def rows(name):
    return json.loads((ROWS / name).read_text())['rows']


C7KEY = 'Qa_stack-1797160264562-33580'
N1KEY = 'Qa_stack-1797077710177-12054'

print('== 1. F-on 1 as the report saw it (rig lane replay, switch on)')
fon1 = journal(REPLAYS / 'replay-shaken-Fon1' / 'journal.jsonl')
f = flags(fon1)
mem = [m for v in fon1 for m in v['smear']['members']]
print('   planes judged %d; with a flagged member %d (%.2f); members flagged %d of %d' % (
    len(f), sum(f), sum(f) / len(f), sum(m['flagged'] for m in mem), len(mem)))
print('   member scores: %s' % ' '.join('%.2f' % m['score'] for m in mem))
print('   member anisotropy: %s' % ' '.join('%.2f' % m['anisotropy'] for m in mem))
print('   kept silent by: %s' % ('fewer than 16 judged planes' if len(f) < 16 else
                                  'under half flagged' if 2 * sum(f) < len(f) else 'nothing (it should speak)'))
print('   four-shot check: %d of %d groups refused for motion (%s)' % (
    motion_refused(fon1), len(fon1), '; '.join(sorted(set((v.get('reason') or 'pass')[:40] for v in fon1)))))

print('== 2. The same frames by the rows: absolute Qa (against C7) and in-group Qg, per group')
fr = rows('Fon1.json')
g = collections.OrderedDict()
for r in fr:
    g.setdefault(r['ordinal'], []).append(r)
for o, rs in g.items():
    rs.sort(key=lambda r: r['member'])
    qa = [r['Qa_stack-1797160264562-33580'] for r in rs]
    qg = [r['Qg'] for r in rs]
    print('   plane %d: Qa %s | Qg %s | Qa spread in the group %.2f' % (
        o + 1, ' '.join('%.2f' % x for x in qa), ' '.join('%.2f' % x for x in qg), max(qa) - min(qa)))
c7 = rows('C7.json')
qa7 = collections.defaultdict(list)
for r in c7:
    qa7[r['ordinal']].append(r[N1KEY])
print('   Qa spread within a group (against n1, the one reference every block has): C7 median %.3f; F-on 1 %.3f' % (
    sorted(max(v) - min(v) for v in qa7.values())[len(qa7) // 2],
    sorted(max(x[N1KEY] for x in rs) - min(x[N1KEY] for x in rs) for rs in g.values())[len(g) // 2]))

print('== 3. Gates on every block and stack')
table = []
# blocks with a replay (rule 2 flags) and earlier stacks
for tag, path, kind in [('C7', REPLAYS / 'replay-still-C7' / 'journal.jsonl', 'still'),
                        ('item 4', REPLAYS / 'replay-item4-underload' / 'journal.jsonl', 'still, GPU load'),
                        ('F-on 1', REPLAYS / 'replay-shaken-Fon1' / 'journal.jsonl', 'furnace running'),
                        ('F-on 2', REPLAYS / 'replay-shaken-Fon2' / 'journal.jsonl', 'furnace running')] + \
        [(t, R5 / ('%s.jsonl.gz' % t), k) for t, k in [
            ('n1', 'still'), ('n2', 'shaken'), ('n3', 'shaken'), ('n4', 'shaken'), ('held', 'still'),
            ('furn', 'furnace running'), ('dense2', 'still'), ('product', 'still'), ('B1', 'still'), ('B5', 'still'),
            ('B7', 'still'), ('nstack2', 'held, furnace late'), ('g', 'unknown'), ('nstack1', 'furnace running')]]:
    lines = journal(path)
    f = flags(lines)
    table.append((tag, kind, 'rule 2', len(f), sum(f), gate_a(f), gate_b(f), motion_refused(lines), len(lines)))
# proxy check where both exist
print('   proxy (any member Qg < 0.978) against rule 2, per group:')
for name, rep in (('C7.json', 'replay-still-C7'), ('Fon1.json', 'replay-shaken-Fon1'), ('Fon2_1.json', 'replay-shaken-Fon2')):
    rs = rows(name)
    pg = collections.defaultdict(bool)
    for r in rs:
        pg[r['ordinal'] + 1] |= r['Qg'] < 0.978
    lines = journal(REPLAYS / rep / 'journal.jsonl')
    agree = sum(pg[v['plane']] == bool(v['smear']['flagged']) for v in lines)
    print('     %s: proxy flags %d, rule 2 flags %d, agree on %d of %d groups' % (
        name, sum(pg.values()), sum(flags(lines)), agree, len(lines)))
for name, kind in [('A.json', 'shaken (after a run, lamp new)'), ('A2_1.json', 'still'), ('B_1.json', 'still, GPU load'),
                   ('A3_1.json', 'borderline'), ('D_1.json', 'still'), ('E_1.json', 'still')] + \
        [('C%d.json' % i, 'decay') for i in range(1, 7)] + [('Foff%d.json' % i, 'decay') for i in range(1, 8)]:
    p = ROWS / name
    if not p.exists():
        continue
    rs = rows(name)
    pg = collections.defaultdict(bool)
    for r in rs:
        pg[r['ordinal']] |= r['Qg'] < 0.978
    f = [pg[k] for k in sorted(pg)]
    key = C7KEY if C7KEY in rs[0] else N1KEY
    qa = sorted(r[key] for r in rs)
    table.append((name[:-5], kind + ' (Qa %.2f %s)' % (qa[len(qa) // 2], 'C7' if key == C7KEY else 'n1'), 'proxy', len(f), sum(f), gate_a(f), gate_b(f),
                  None, None))
print('   %-10s %-34s %-6s %6s %7s %-9s %-14s %s' % ('block', 'kind', 'flags', 'judged', 'flagged', 'today', '8 planes, 3/4',
                                                    'motion refusals'))
for t in table:
    print('   %-10s %-34s %-6s %6d %7d %-9s %-14s %s' % (t[0], t[1], t[2], t[3], t[4], 'speaks' if t[5] else '-',
                                                       'speaks' if t[6] else '-',
                                                       '-' if t[7] is None else '%d of %d' % (t[7], t[8])))

print('== 4. Short-stack risk of gate (b): the largest flagged share in 8 consecutive planes of the still stacks')
for tag, path in [('C7', REPLAYS / 'replay-still-C7' / 'journal.jsonl'),
                  ('item 4', REPLAYS / 'replay-item4-underload' / 'journal.jsonl')] + \
        [(t, R5 / ('%s.jsonl.gz' % t)) for t in ('n1', 'held', 'dense2', 'product', 'B1', 'B5', 'B7', 'g', 'nstack2')]:
    f = flags(journal(path))
    w = max((sum(f[i:i + 8]) for i in range(max(1, len(f) - 7))), default=0)
    print('   %-8s %2d planes: most flagged in 8 consecutive planes %d of 8; flagged planes %s' % (
        tag, len(f), w, [i + 1 for i, x in enumerate(f) if x]))


def tail(n, p, k):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


print('   binomial, 8 planes, at least 6 flagged, independent planes: p 0.05 -> %.5f; 0.17 -> %.4f; 0.28 -> %.3f' % (
    tail(8, 0.05, 6), tail(8, 0.17, 6), tail(8, 0.28, 6)))
print('   the same for today\'s rule at 16 planes, at least 8: p 0.17 -> %.4f; 0.28 -> %.3f' % (
    tail(16, 0.17, 8), tail(16, 0.28, 8)))

print('== 5. Recall of gate (b) on 8 consecutive planes of the shaken stacks (as if each window were a short stack)')
for tag, path in [('F-on 2', REPLAYS / 'replay-shaken-Fon2' / 'journal.jsonl')] + \
        [(t, R5 / ('%s.jsonl.gz' % t)) for t in ('n2', 'n3', 'n4', 'nstack1', 'furn')]:
    f = flags(journal(path))
    win = [sum(f[i:i + 8]) for i in range(len(f) - 7)]
    print('   %-8s %2d planes, %2d windows: windows with 6 or more of 8 flagged %d (%.2f); fewest flagged in a window %d' % (
        tag, len(f), len(win), sum(w >= 6 for w in win), sum(w >= 6 for w in win) / len(win), min(win)))
