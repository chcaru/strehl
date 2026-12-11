"""Member offsets of a series before and after the stillness's placement moved onto the engine's measurement.

    python -I compare_placement.py <before.json> <after.json>

Per member 2-4 and axis: the offset difference (after - before) over the groups (rms, largest, signed mean), each
against the stated errors (before: the windows' spread / sqrt(windows); after: the engine's sigma); per group the
readings the stillness reports (drift rms, worst, past quarter / past half) and their summaries; the engine's
acceptance.
"""
import json
import math
import sys

a = json.load(open(sys.argv[1]))['groups']
b = json.load(open(sys.argv[2]))['groups']
assert len(a) == len(b)


def num(v):
    return float('nan') if v is None else float(v)


print('groups', len(a))
for k in (2, 3, 4):
    for ax, name in ((0, 'x'), (1, 'y')):
        d, z, sa, sb = [], [], [], []
        for ga, gb in zip(a, b):
            ma = ga['placement']['members'][k - 1]
            mb = gb['placement']['members'][k - 1]
            oa, ob = num(ma['offset'][ax]), num(mb['offset'][ax])
            if math.isnan(oa) or math.isnan(ob):
                continue
            diff = ob - oa
            d.append(diff)
            se_a = num(ma['spread'][ax]) / math.sqrt(max(ma['windows'], 1))
            se_b = num(mb.get('sigma', [None, None])[ax])
            sa.append(se_a)
            sb.append(se_b)
            comb = math.sqrt(se_a ** 2 + (se_b if not math.isnan(se_b) else 0) ** 2)
            z.append(abs(diff) / comb if comb > 0 else float('inf'))
        n = len(d)
        rms = math.sqrt(sum(x * x for x in d) / n)
        print('member %d %s: n %d  diff rms %.4f  largest %.4f  mean %+.4f  |  stated error before median %.4f, after '
              'median %.4f  |  |diff| over the combined error: median %.2f, over 2: %d of %d' % (
                  k, name, n, rms, max(abs(x) for x in d), sum(d) / n, sorted(sa)[n // 2], sorted(sb)[n // 2],
                  sorted(z)[n // 2], sum(1 for x in z if x > 2), n))

print()
print('group  drift x / y before -> after          worst before -> after   past1/4   past1/2   accepted')
s = {'pq': [0, 0], 'ph': [0, 0], 'worst': [[], []], 'dx': [[], []], 'dy': [[], []]}
for i, (ga, gb) in enumerate(zip(a, b)):
    pa, pb = ga['placement'], gb['placement']
    acc = ''.join('y' if m.get('accepted') else 'n' for m in pb['members'][1:])
    print('%3d   %.3f / %.3f -> %.3f / %.3f        %.3f -> %.3f          %s->%s   %s->%s   %s' % (
        i, pa['drift_rms'][0], pa['drift_rms'][1], pb['drift_rms'][0], pb['drift_rms'][1], pa['worst'], pb['worst'],
        len(pa['past_quarter']) > 0 and 'y' or 'n', len(pb['past_quarter']) > 0 and 'y' or 'n',
        len(pa['past_half']) > 0 and 'y' or 'n', len(pb['past_half']) > 0 and 'y' or 'n', acc))
    for j, p in enumerate((pa, pb)):
        s['pq'][j] += len(p['past_quarter']) > 0
        s['ph'][j] += len(p['past_half']) > 0
        s['worst'][j].append(p['worst'])
        s['dx'][j].append(p['drift_rms'][0])
        s['dy'][j].append(p['drift_rms'][1])
n = len(a)
print()
print('groups with a member past a quarter: %d -> %d of %d (%.0f %% -> %.0f %%)' % (
    s['pq'][0], s['pq'][1], n, 100 * s['pq'][0] / n, 100 * s['pq'][1] / n))
print('groups with a member past half:     %d -> %d of %d (%.0f %% -> %.0f %%)' % (
    s['ph'][0], s['ph'][1], n, 100 * s['ph'][0] / n, 100 * s['ph'][1] / n))
med = lambda v: sorted(v)[len(v) // 2]
print('median worst %.3f -> %.3f; median drift x %.3f -> %.3f, y %.3f -> %.3f' % (
    med(s['worst'][0]), med(s['worst'][1]), med(s['dx'][0]), med(s['dx'][1]), med(s['dy'][0]), med(s['dy'][1])))
na = sum(1 for g in b for m in g['placement']['members'][1:] if not m.get('accepted'))
print('members the engine does not accept for the exact assembly: %d of %d' % (na, 3 * n))
reasons = {}
for g in b:
    for m in g['placement']['members'][1:]:
        if m.get('reason'):
            reasons[m['reason']] = reasons.get(m['reason'], 0) + 1
print('reasons:', reasons)
