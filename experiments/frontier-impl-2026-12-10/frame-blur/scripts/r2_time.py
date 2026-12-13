"""Lane frame-blur, round 2: the time structure of the beetle's smear.

  python r2_time.py <rows-slim.jsonl.gz> <members-a.jsonl.gz>

Per frame an absolute smear index, as fb_abs.py: the frame's y-over-x power in band H (half resolution, tiles in
focus at its plane by n1's member-1 ring 2) over n1's frames' at the same plane, median over tiles, square root
(A = 1 as sharp along y as the still stack; lower when smeared along y). Member times: the group's capture_intent
plus the member's ready time (events.jsonl), as fb_cause.py.

Printed per stack (n2, n3, n4) and for the three together:
- runs of flagged frames (rule 2) in capture order against independence at the stack's rate (expected mean run
  length 1 / (1 - p)), with a permutation test (2 000 shuffles) of the number of runs;
- the autocorrelation of A over lags 1 to 12 frames, against the +-2 / sqrt(n) band;
- a Lomb-Scargle periodogram of A against time (periods 8 s to 15 min), its highest peak and the chance a shuffle
  of the same values gives a higher one (500 shuffles); and the same over 8 to 240 s after the plane order is
  removed (A less its running median over 21 frames), since A also drifts with the plane.
"""
import collections
import gzip
import json
import pathlib
import sys

import numpy as np
from scipy.signal import lombscargle

CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night3')
rows = [json.loads(l) for l in gzip.open(sys.argv[1], 'rt')]
rows = [r for r in rows if r['tag'] in ('n1', 'n2', 'n3', 'n4')]
mem = {(m['stack'], m['frame']): m for m in (json.loads(l) for l in gzip.open(sys.argv[2], 'rt'))}
n1 = [r for r in rows if r['tag'] == 'n1']
first = {r['ordinal']: r for r in n1 if r['member'] == 1}
ords = sorted(first)
best = np.array(ords)[np.array([first[o]['ring2'] for o in ords]).argmax(0)]
ref = collections.defaultdict(list)
for r in n1:
    p = np.array(r['sec'])
    ref[r['ordinal']].append(p[:, 2] / p[:, 0])
ref = {o: np.median(np.array(v), axis=0) for o, v in ref.items()}


def when(stack):
    intent = collections.defaultdict(list)
    for l in open(CAPS / stack / 'events.jsonl', encoding='utf-8'):
        e = json.loads(l)
        if e['event'] == 'capture_intent':
            intent[e['data']['ordinal']].append(e['unix_ms'])
    return intent


series = {}
for tag in ('n2', 'n3', 'n4'):
    rs = [r for r in rows if r['tag'] == tag]
    intent = when(rs[0]['stack'])
    seen = collections.Counter()
    gt = {}
    for r in sorted(rs, key=lambda r: (r['t_ms'], r['member'])):
        k = (r['ordinal'], r['group'])
        if k not in gt:
            gt[k] = intent[r['ordinal']][min(seen[r['ordinal']], len(intent[r['ordinal']]) - 1)]
            seen[r['ordinal']] += 1
        r['when'] = gt[k] / 1000 + (r['member_s'] or 0)
    out = []
    for r in sorted(rs, key=lambda r: r['when']):
        t = np.where(np.abs(best - r['ordinal']) <= 1)[0]
        if len(t) < 3:
            continue
        p = np.array(r['sec'])
        a = float(np.sqrt(np.median((p[t, 2] / p[t, 0]) / ref[r['ordinal']][t])))
        m = mem[(r['stack'], r['frame'])]
        out.append((r['when'], a, bool(m['s'] < 0.94 and m['aniso'] < 0.96)))
    series[tag] = out


def runs(f):
    n, k = 0, 0
    lens = []
    for x in f:
        if x:
            k += 1
        elif k:
            lens.append(k)
            k = 0
    if k:
        lens.append(k)
    return lens


rng = np.random.default_rng(3)
allt, alla = [], []
for tag, s in list(series.items()) + [('n2-n4', sum(series.values(), []))]:
    t = np.array([x[0] for x in s])
    a = np.array([x[1] for x in s])
    f = np.array([x[2] for x in s])
    if tag != 'n2-n4':
        p = f.mean()
        lens = runs(f)
        nr = len(lens)
        sh = [len(runs(rng.permutation(f))) for _ in range(2000)]
        ac = [float(np.corrcoef(a[:-k], a[k:])[0, 1]) for k in range(1, 13)]
        print('== %s: %d frames, flagged %.2f; runs %d, mean length %.2f (independence: %.2f; shuffles give %.1f to %.1f runs, '
              'fewer than observed in %.2f)' % (tag, len(f), p, nr, np.mean(lens), 1 / (1 - p), np.percentile(sh, 2.5),
                                                np.percentile(sh, 97.5), np.mean(np.array(sh) < nr)))
        print('   longest run %d; A median %.3f; autocorrelation of A, lags 1-12 frames: %s (band +-%.2f)' % (
            max(lens), np.median(a), ' '.join('%.2f' % x for x in ac), 2 / np.sqrt(len(a))))
    if tag != 'n2-n4':
        # the same with the plane order removed: A less its running median over 21 frames (about five groups)
        from scipy.ndimage import median_filter
        res = a - median_filter(a, size=21, mode='nearest')
        acr = [float(np.corrcoef(res[:-k], res[k:])[0, 1]) for k in range(1, 9)]
        per2 = np.geomspace(8, 240, 300)
        pr = lombscargle(t - t[0], res - res.mean(), 2 * np.pi / per2, normalize=True)
        j = int(np.argmax(pr))
        mr = [lombscargle(t - t[0], rng.permutation(res - res.mean()), 2 * np.pi / per2, normalize=True).max()
              for _ in range(500)]
        print('   detrended (A less its 21-frame running median): autocorrelation lags 1-8: %s; periodogram 8-240 s: '
              'peak at %.0f s (power %.3f), shuffles exceed it in %.2f' % (
                  ' '.join('%.2f' % x for x in acr), per2[j], pr[j], np.mean(np.array(mr) >= pr[j])))
    per = np.geomspace(8, 900, 400)
    w = 2 * np.pi / per
    y = a - a.mean()
    pw = lombscargle(t - t[0], y, w, normalize=True)
    i = int(np.argmax(pw))
    mx = [lombscargle(t - t[0], rng.permutation(y), w, normalize=True).max() for _ in range(500)]
    print('   %s periodogram: highest peak at %.0f s (power %.3f); shuffles exceed it in %.2f of 500' % (
        tag, per[i], pw[i], np.mean(np.array(mx) >= pw[i])))
