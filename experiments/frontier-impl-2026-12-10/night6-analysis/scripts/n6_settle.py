"""Night 6 analysis, question 1: how long after the furnace stops are the beetle's frames still?

  python n6_settle.py <rig records dir> <out dir>

Measure: the blur reviewer's absolute Qa (detail along y against x, relative to a still reference at the same focus
and exposure; median over the four colour planes; rb_analyse + rb_n4score's ref_of / qa, unchanged). Below 1 means
detail lost along y relative to x.

Order (fixed before tonight's blocks were scored):
1. Reproduction: night 4's C7 and F-on 2 against all of C7 and C7's first group, against the review's figures.
2. Nulls first: each still block's frames against its own other seven groups (leave one group out): C7, P3, P4, P5.
3. Failing inputs: F-on 2 (furnace running) against C7; night 5's S-on against A1 at the same planes.
4. Tonight's blocks P1 to P5, each against three references:
   R_late: the other late blocks of tonight (P3 to P5; a late block leaves itself out);
   R_A: tonight's arm A at the two planes either side of 62 739 (62 734 and 62 743), shot 18 min after the stop;
   R_C7: all of night 4's C7 (24.9 min after a stop; another night, the fan on).
5. Per group: minutes since the stop (first idle thermostat read) and since the hold went on.
6. The in-group measures that need no reference: the reviewer's M (Qg < 0.978 share) and the lane's rule 2, against
   night 4's stored M shares; the checker's own flags come from the replays (n6_fan.py reads them).
7. The decay table over every block with a known time since a stop: night 4's stored rows (against C7's first group,
   rescaled by the review's measured 1.0102 to stand for all of C7), night 5's S-after and the ordinary Start
   (round 14's stored rows, against A1 and A3 member 1), tonight's P blocks (against R_late and R_C7).
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import n6_common as C  # noqa: E402

rec, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
EXP = pathlib.Path(__file__).resolve().parents[2]
lines = []


def say(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def thermo(path):
    return [json.loads(l) for l in open(path, encoding='utf-8-sig')]


def stops(th):
    """(first running read, first idle read after it) for every running period: unix ms."""
    res, prev, start = [], None, None
    for r in th:
        if r.get('state') is None:
            continue
        if r['state'] == 1 and (prev is None or prev['state'] == 0):
            start = r['unix_ms']
        if prev is not None and prev['state'] == 1 and r['state'] == 0:
            res.append((start, r['unix_ms']))
        prev = r
    return res


R = {t: C.rows(t) for t in ('P1', 'P2', 'P3', 'P4', 'P5', 'C7', 'Fon2', 'A6', 'A1', 'Son', 'Start')}
G = {t: C.groups(v) for t, v in R.items()}
say('frames:', {t: len(v) for t, v in R.items()})
for t in ('P1', 'P2', 'P3', 'P4', 'P5', 'C7', 'Fon2'):
    foc = sorted({r['focus'] for r in R[t]})
    sh = sorted({r['shutter'] for r in R[t]})
    say('  %s focus %s shutter %s groups %d' % (t, foc, sh, len(G[t])))

specs = lambda rs: [C.spec(r) for r in rs]  # noqa: E731
res = {}

# 1. reproduction
c7g = list(G['C7'].values())
ref_c7all = C.ref_of(specs(R['C7']))
ref_c7g0 = C.ref_of(specs(c7g[0]))
for t in ('C7', 'Fon2'):
    a = [C.qa(C.spec(r), ref_c7all)[0] for r in R[t]]
    b = [C.qa(C.spec(r), ref_c7g0)[0] for r in R[t]]
    res['repro_%s_vs_C7all' % t] = C.summ(a)
    say('1. %-5s vs C7 all   %s' % (t, C.summ(a)))
    say('   %-5s vs C7 g0    %s ; ratio all/g0 median %.4f' % (t, C.summ(b), np.median(np.array(a) / np.array(b))))
say('   review (score-review.txt): C7 vs C7all 1.002 / p10 0.986 / min 0.976; Fon2 vs C7all 0.369 / 0.267 / 0.141')

# 2. nulls: leave one group out within a block
for t in ('C7', 'P3', 'P4', 'P5', 'P1', 'P2'):
    v = []
    for g, mem in G[t].items():
        others = [r for gg, m in G[t].items() if gg != g for r in m]
        ref = C.ref_of(specs(others))
        v += [C.qa(C.spec(r), ref)[0] for r in mem]
    res['logo_%s' % t] = C.summ(v)
    say('2. %-3s against its own other groups: %s' % (t, C.summ(v)))

# 3. failing inputs
v = [C.qa(C.spec(r), ref_c7all) for r in R['Fon2']]
say('3. Fon2 vs C7 all: %s theta median %.1f' % (C.summ([x[0] for x in v]), np.median([x[1] for x in v])))
a1p = {}
for r in R['A1']:
    a1p.setdefault(r['focus'], []).append(r)
refA1 = {f: C.ref_of(specs(m)) for f, m in a1p.items()}
v = [C.qa(C.spec(r), refA1[r['focus']])[0] for r in R['Son'] if r['focus'] in refA1]
res['fail_Son_vs_A1'] = C.summ(v)
say('   Son vs A1 (same planes, A1 alone): %s ; review n5: S-on vs A1 0.566' % C.summ(v))

# 4. tonight's blocks against three references
late = ('P3', 'P4', 'P5')
a6f = sorted({r['focus'] for r in R['A6']})
lo = max(f for f in a6f if f <= 62739)
hi = min(f for f in a6f if f >= 62739)
ref_A = C.ref_of(specs([r for r in R['A6'] if r['focus'] in (lo, hi)]))
say('4. R_A: arm A planes at focus %d and %d (%d frames)' % (lo, hi, sum(r['focus'] in (lo, hi) for r in R['A6'])))
refs_late = {t: C.ref_of(specs([r for tt in late if tt != t for r in R[tt]])) for t in ('P1', 'P2') + late}

th6 = thermo(rec / 'night6' / 'thermostat.jsonl')
st6 = stops(th6)
say('   night 6 running periods (last running read, first idle read):', st6)
stop6 = st6[-1][1]
hold6 = stop6 - 14000          # the stand went on 02:41:08, 14 s before the 02:41:22 idle read (probe.jsonl)
frames = []
for t in ('P1', 'P2', 'P3', 'P4', 'P5'):
    per = {}
    for rn, ref in (('late', refs_late[t]), ('A', ref_A), ('C7', ref_c7all)):
        per[rn] = [C.qa(C.spec(r), ref) for r in R[t]]
    ig, l2 = [], []
    for g, mem in G[t].items():
        ig += C.ingroup(mem)
        f, _ = C.lane_rule2(mem)
        l2 += f if f else [None] * 4
    mins = [(r['t_ms'] - stop6) / 60000 for r in R[t]]
    for i, r in enumerate(R[t]):
        frames.append(dict(block=t, frame=r['frame'], group=r['group'], member=r['member'], t_ms=r['t_ms'],
                           min_since_stop=mins[i], min_since_hold=(r['t_ms'] - hold6) / 60000,
                           Qa_late=per['late'][i][0], th_late=per['late'][i][1], Qa_A=per['A'][i][0],
                           Qa_C7=per['C7'][i][0], th_C7=per['C7'][i][1]))
    gq = {}
    for g, mem in G[t].items():
        for r, q in zip(mem, C.ingroup(mem)):
            gq[r['frame']] = q
    for f in frames:
        if f['block'] == t:
            f['Qg'] = gq.get(f['frame'])
    l2n = [x for x in l2 if x is not None]
    res['block_%s' % t] = dict(minutes=[round(min(mins), 2), round(max(mins), 2)],
                               late=C.summ([x[0] for x in per['late']]), A=C.summ([x[0] for x in per['A']]),
                               C7=C.summ([x[0] for x in per['C7']]),
                               theta_late_soft=float(np.median([x[1] for x in per['late'] if x[0] < 0.97]))
                               if any(x[0] < 0.97 for x in per['late']) else None,
                               M_share=round(float(np.mean(np.array(ig) < 0.978)), 3),
                               rule2_share=round(float(np.mean(l2n)), 3) if l2n else None)
    b = res['block_%s' % t]
    say('   %s %.1f-%.1f min | vs late %s | vs A %s | vs C7 %s | theta(soft, late) %s | M share %.3f | rule 2 %s' % (
        t, b['minutes'][0], b['minutes'][1], b['late'], b['A'], b['C7'], b['theta_late_soft'], b['M_share'],
        b['rule2_share']))

# M reproduction on C7 against night 4's stored Qg
st_c7 = {r['frame']: r for r in json.load(open(EXP / 'reviews' / 'frame-blur' / 'results' / 'night4' / 'lane-rows' /
                                               'C7.json'))['rows']}
d = []
for g, mem in G['C7'].items():
    for r, q in zip(mem, C.ingroup(mem)):
        if r['frame'] in st_c7:
            d.append(abs(q - st_c7[r['frame']]['Qg']))
say('6. M (Qg) on C7 against night 4 stored rows: %d frames, max |diff| %.2e' % (len(d), max(d)))
m_c7 = [q for mem in G['C7'].values() for q in C.ingroup(mem)]
say('   C7 M share %.3f (stored 0.000)' % np.mean(np.array(m_c7) < 0.978))

# 5./7. decay table over every block with a known time since a stop
th4 = thermo(rec / 'night4' / 'thermostat.jsonl')
st4 = stops(th4)
say('7. night 4 running periods:', st4)
th5 = thermo(rec / 'night5' / 'thermostat.jsonl')
st5 = stops(th5)
say('   night 5 running periods:', st5)


def since(t_ms, st):
    """Minutes since the last running period's first idle read; -1 while a period runs (to its first idle read)."""
    if any(a <= t_ms < b for a, b in st):
        return -1.0
    prev = [s for s in st if s[1] <= t_ms]
    return (t_ms - prev[-1][1]) / 60000 if prev else None


dec = []
ln = EXP / 'reviews' / 'frame-blur' / 'results' / 'night4' / 'lane-rows'
for p in sorted(ln.glob('*.json')):
    tag = p.stem
    if tag in ('C7-vs-n1planes', 'C7'):     # C7 is the reference itself; tonight's settle rows use it via R_C7
        continue
    d = json.load(open(p))
    for r in d['rows']:
        q = r.get('Qa_stack-1797160264562-33580')
        if q is not None:
            q, ref = q * 1.0102, 'C7 (first group x 1.0102)'
        else:   # A and C1 to C6 were scored against n1 only; the review's timeline divides by C7's 0.917 against n1
            q, ref = r['Qa_stack-1797077710177-12054'] / 0.917, 'n1 / 0.917 (the review timeline)'
        dec.append(dict(night=4, block=tag, t_ms=r['t_ms'], min_since_stop=since(r['t_ms'], st4), Qa=q,
                        Qg=r.get('Qg'), ref=ref))
r14 = json.load(open(EXP / 'frame-blur' / 'results' / 'r14' / 'abs.json'))
seen = set()
for pl in r14['planes']:
    for f in pl['frames']:
        if f['stack'] in ('S-after', 'ordinary', 'A2') and (f['stack'], f['frame']) not in seen:
            seen.add((f['stack'], f['frame']))
            dec.append(dict(night=5, block=f['stack'], t_ms=f['t_ms'], min_since_stop=since(f['t_ms'], st5),
                            Qa=f['Qa'], ref='A1 and A3 member 1 (round 14)'))
for f in frames:
    dec.append(dict(night=6, block=f['block'], t_ms=f['t_ms'], min_since_stop=f['min_since_stop'], Qa=f['Qa_late'],
                    Qa_C7=f['Qa_C7'], Qg=f['Qg'], ref='tonight P3-P5 (leave the block out)'))
say('   decay rows:', len(dec))
blocks = {}
for d in dec:
    blocks.setdefault((d['night'], d['block']), []).append(d)
table = []
for (n, b), v in blocks.items():
    ms = [x['min_since_stop'] for x in v if x['min_since_stop'] is not None]
    q = [x['Qa'] for x in v]
    table.append(dict(night=n, block=b, from_min=round(min(ms), 1) if ms else None,
                      to_min=round(max(ms), 1) if ms else None, **C.summ(q), ref=v[0]['ref']))
table.sort(key=lambda r: (r['from_min'] if r['from_min'] is not None else 1e9))
say('   %-6s %-9s %11s  %6s %6s %6s %6s %5s  %s' % ('night', 'block', 'minutes', 'median', 'p10', 'min', 'share', 'n',
                                                   'reference'))
for r in table:
    say('   %-6s %-9s %5s-%-5s  %6.3f %6.3f %6.3f %6.2f %5d  %s' % (
        r['night'], r['block'], r['from_min'], r['to_min'], r['median'], r['p10'], r['min'], r['share_under'],
        r['n'], r['ref']))
say('   per group (median Qa of its four frames, minutes since the stop), blocks starting 5 to 16 min after a stop:')
for (n, b), v in sorted(blocks.items(), key=lambda kv: min(x['min_since_stop'] or 1e9 for x in kv[1])):
    ms = [x['min_since_stop'] for x in v if x['min_since_stop'] is not None]
    if not ms or not (5 <= min(ms) <= 16):
        continue
    byg = {}
    for x in v:
        byg.setdefault(x['t_ms'], []).append(x['Qa'])
    st = sorted(byg)
    say('   n%d %-8s ' % (n, b) + ' '.join('%.1f:%.3f' % ((t - v[0]['t_ms']) / 60000 + min(ms) if False else
                                                         [x['min_since_stop'] for x in v if x['t_ms'] == t][0],
                                                         np.median(byg[t])) for t in st))
(out / 'settle.json').write_text(json.dumps(dict(summary=res, frames=frames, decay=dec, table=table)))
(out / 'settle.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
