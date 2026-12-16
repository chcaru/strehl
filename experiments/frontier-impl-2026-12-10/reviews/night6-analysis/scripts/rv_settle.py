"""Review of the night 6 analysis: the settle, re-measured with this review's own estimator (rv_common).

  python rv_settle.py > results/settle.txt

Order: failing input and null first, then night 6's blocks against several references, per group with the
clock, the direction of each soft frame, night 5's ordinary Start against A1 at its own planes, and the scarab's
two settle series (day 2) against their own pre-release frames.
"""
import collections
import json
import time

import numpy as np

import rv_common as R

def minutes(fr, stop_ms):
    return (fr['t'] - stop_ms) / 60000.0


def groups(frs):
    g = collections.OrderedDict()
    for f in frs:
        g.setdefault((f['stack'], f['group']), []).append(f)
    return list(g.values())


def block_table(name, frs, ref, tiles, stop_ms, k=1, line=0.970):
    qs = [R.q(R.maps(f), ref, tiles, k) for f in frs]
    t = [minutes(f, stop_ms) for f in frs]
    print('  %-6s %5.1f-%5.1f min | %s' % (name, min(t), max(t), R.summ(qs, line)))
    return qs, t


def main():
    k = 1
    tags = ['P1', 'P2', 'P3', 'P4', 'P5', 'A6', 'C7', 'Fon2', 'A1', 'Start', 'Son']
    F = {t: [f for f in R.frames(t) if f['tier'] == 'base'] for t in tags}
    for t in tags:
        print(t, len(F[t]), 'frames; focus', sorted(set(f['focus'] for f in F[t]))[:3], '...')
    stop6 = 1797331282790  # 02:41:22.8, the first idle read (lane: same)
    print()
    print('1. Failing input and null first (scale sigma 0.6; tiles chosen on the reference alone)')
    refC7 = R.mean_maps(F['C7'])
    tC7 = R.choose(refC7, k)
    for name in ('Fon2', 'C7'):
        qs = [R.q(R.maps(f), refC7, tC7, k) for f in F[name]]
        print('  %-5s vs all of C7: %s' % (name, R.summ(qs)))
    for name in ('C7', 'P3', 'P4', 'P5'):
        gs = groups(F[name])
        qs = []
        for i, g in enumerate(gs):
            others = [f for j, h in enumerate(gs) if j != i for f in h]
            ref = R.mean_maps(others)
            tl = R.choose(ref, k)
            qs += [R.q(R.maps(f), ref, tl, k) for f in g]
        print('  %-5s each group vs its own other seven: %s' % (name, R.summ(qs)))
    # scale 0 too, the failing input
    qs0 = [R.q(R.maps(f), refC7, R.choose(refC7, 0), 0) for f in F['Fon2']]
    print('  Fon2 vs C7 at sigma 1.0: %s' % R.summ(qs0))
    print()
    print('2. Night 6 blocks against different references (frame Q; median etc.)')
    refs = {}
    for name in ('P1', 'P2', 'P3', 'P4', 'P5'):
        late = [f for b in ('P3', 'P4', 'P5') if b != name for f in F[b]]
        refs[name] = R.mean_maps(late)
    refP5 = R.mean_maps(F['P5'])
    refP1 = R.mean_maps(F['P1'])
    a6near = [f for f in F['A6'] if f['focus'] in (62734, 62743)]
    refA6 = R.mean_maps(a6near)
    print('  arm A frames at 62734 / 62743:', len(a6near))
    allq = {}
    for name in ('P1', 'P2', 'P3', 'P4', 'P5'):
        out = []
        for lab, ref in (('late (leave out)', refs[name]), ('P5 alone', refP5), ('arm A near', refA6),
                         ('P1 (a shaken ref)', refP1)):
            tl = R.choose(ref, k)
            qs = [R.q(R.maps(f), ref, tl, k) for f in F[name]]
            out.append('%s: %.4f / %.4f / %.3f' % (lab, np.median(qs), np.percentile(qs, 10), (np.array(qs) < 0.97).mean()))
            if lab.startswith('late'):
                allq[name] = qs
        t = [minutes(f, stop6) for f in F[name]]
        print('  %s %4.1f-%4.1f | %s' % (name, min(t), max(t), ' | '.join(out)))
    # No reference at all: the raw y/x ratio of each frame over the same tiles, normalised by P3-P5's median
    print()
    print('  no reference: raw Eyy/Exx per frame on tiles chosen from all five blocks, over P3-P5 median')
    allref = R.mean_maps([f for b in ('P1', 'P2', 'P3', 'P4', 'P5') for f in F[b]])
    tl = R.choose(allref, k)
    raw = {}
    for name in ('P1', 'P2', 'P3', 'P4', 'P5'):
        raw[name] = []
        for f in F[name]:
            m = R.maps(f)
            r = np.mean([np.log(m[g][tl][:, 3 * k + 1].sum() / m[g][tl][:, 3 * k].sum()) for g in ('G1', 'G2')])
            raw[name].append(r)
    base = np.median(raw['P3'] + raw['P4'] + raw['P5'])
    for name in raw:
        v = np.exp((np.array(raw[name]) - base) / 2)
        print('  %s %s' % (name, R.summ(v)))
    # slow trend in the still blocks: regress late-block group medians on time
    print()
    print('3. Per group (median Q of its four frames against the late blocks, leave out) with the clock')
    for name in ('P1', 'P2', 'P3', 'P4', 'P5'):
        ref = refs[name]
        tl = R.choose(ref, k)
        row = []
        for g in groups(F[name]):
            qs = [R.q(R.maps(f), ref, tl, k) for f in g]
            row.append('%.2f:%.3f(min %.3f)' % (minutes(g[0], stop6), np.median(qs), min(qs)))
        print('  %s %s' % (name, ' '.join(row)))
    xs, ys = [], []
    for name in ('P3', 'P4', 'P5'):
        ref = refs[name]
        tl = R.choose(ref, k)
        for g in groups(F[name]):
            xs.append(minutes(g[0], stop6))
            ys.append(np.median([R.q(R.maps(f), ref, tl, k) for f in g]))
    xs, ys = np.array(xs), np.array(ys)
    sl = np.polyfit(xs, ys, 1)[0]
    rng = np.random.default_rng(1)
    bs = []
    for _ in range(2000):
        i = rng.integers(0, len(xs), len(xs))
        bs.append(np.polyfit(xs[i], ys[i], 1)[0])
    print('  slope of the still blocks P3-P5 against time: %.5f per min (bootstrap 90 %% %.5f to %.5f)' % (
        sl, np.percentile(bs, 5), np.percentile(bs, 95)))
    # Against arm A for P3-P5 by time (arm A is 18 min)
    print()
    print('4. Direction of the loss (sigma 1.0) of each soft frame (Q < 0.97), night 6, against the late blocks')
    for name in ('P1', 'P2'):
        ref = refs[name]
        tl = R.choose(ref, 0)
        ths = []
        for f, qq in zip(F[name], allq[name]):
            if qq < 0.97:
                th, amp = R.direction(R.maps(f), ref, tl, 0)
                ths.append(th)
        if not ths:
            print('  %s no frame under 0.97 on these tiles' % name)
            continue
        print('  %s %d soft frames, direction median %.0f deg (p10 %.0f, p90 %.0f)' % (
            name, len(ths), np.median(ths), np.percentile(ths, 10), np.percentile(ths, 90)))
    tlf = R.choose(refC7, 0)
    ths = [R.direction(R.maps(f), refC7, tlf, 0)[0] for f in F['Fon2']]
    print('  Fon2 (furnace running) vs C7: direction median %.0f deg (p10 %.0f, p90 %.0f)' % (
        np.median(ths), np.percentile(ths, 10), np.percentile(ths, 90)))
    print()
    print('5. Night 5 ordinary Start against A1 at the same planes (A1: 15.2 min after a call, lamp 0.2-4 min)')
    stop5 = time.mktime(time.strptime('2026-12-14 03:45:59', '%Y-%m-%d %H:%M:%S')) * 1000
    byp = collections.defaultdict(list)
    for f in F['A1']:
        byp[f['focus']].append(f)
    for g in groups(F['Start']):
        foc = g[0]['focus']
        ref = R.mean_maps(byp[foc])
        tl = R.choose(ref, k)
        qs = [R.q(R.maps(f), ref, tl, k) for f in g]
        lv = [R.level(R.maps(f), ref, tl, k) for f in g]
        th = [R.direction(R.maps(f), ref, R.choose(ref, 0), 0) for f in g]
        print('  %s plane %s focus %s %5.2f min | Q %s | level %s | dir %s' % (
            g[0]['stack'][-6:], g[0]['plane'], foc, minutes(g[0], stop5),
            ' '.join('%.3f' % x for x in qs), ' '.join('%.3f' % x for x in lv),
            ' '.join('%.0f/%.2f' % x for x in th)))
    print('  S-on (furnace running) against A1 at the same planes:')
    qs, ths = [], []
    for f in F['Son']:
        ref = R.mean_maps(byp[f['focus']])
        qs.append(R.q(R.maps(f), ref, R.choose(ref, k), k))
        ths.append(R.direction(R.maps(f), ref, R.choose(ref, 0), 0)[0])
    print('   %s ; direction median %.0f' % (R.summ(qs), np.median(ths)))


if __name__ == '__main__':
    main()
