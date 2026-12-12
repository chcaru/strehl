"""Lane frame-blur, round 4: the absolute measure W against minutes since the furnace last stopped.

  python r4_decay.py <rows-slim.jsonl.gz> <rows-r3-slim.jsonl.gz>

Series at one position with a still reference of their own (the median, per tile and sector, of their frames
before any furnace run): day 2's settle series a1 and a2 (single 1 s frames every 20 s; scarab at 59 824), night 2's
1 s probes (scarab at 56 500; reference the control's probes 0 to 9). W as r3_whole.W (worst direction over best,
against the reference). Printed: W per minute-bin after the stop, and the first minute after which every frame stays
at or above the still range's floor (the reference frames' own lowest W against their median).

The beetle (night 3) has no series at one position; its stacks are tabulated in the record from round 3's figures.
"""
import collections
import datetime
import gzip
import json
import sys

import numpy as np

import r3_whole as rw

slim = rw.load(sys.argv[1])


def ts(day, hms):
    return datetime.datetime.strptime(day + ' ' + hms, '%Y-%m-%d %H:%M:%S').timestamp() * 1000


def median_ref(rs):
    return dict(sec=np.median(np.array([r['sec'] for r in rs]), axis=0).tolist(),
                clip=np.max(np.array([r['clip'] for r in rs]), axis=0).tolist(), frame='median', stack='-', focus=0)


def report(name, rs, still, stop_ms, run_ms):
    ref = median_ref(still)
    floor = min(rw.W(r, ref)[0] for r in still)
    rows = []
    for r in sorted(rs, key=lambda r: r['t_ms']):
        w = rw.W(r, ref)
        if w is None:
            continue
        rows.append(((r['t_ms'] - stop_ms) / 60000, w[0], rw.AX[w[1]], r['t_ms']))
    print('== %s: still reference %d frames, their floor %.3f; furnace ran from %s, stopped %s' % (
        name, len(still), floor, datetime.datetime.fromtimestamp(run_ms / 1000).strftime('%H:%M:%S'),
        datetime.datetime.fromtimestamp(stop_ms / 1000).strftime('%H:%M:%S')))
    run = [w for m, w, a, t in rows if run_ms <= t < stop_ms]
    print('   while running: n %d, W median %.3f, min %.3f' % (len(run), np.median(run), min(run)) if run else '   running: none')
    after = [(m, w, a) for m, w, a, t in rows if t >= stop_ms]
    bins = [(0, 1), (1, 2), (2, 4), (4, 7), (7, 10), (10, 15), (15, 20), (20, 30)]
    for lo, hi in bins:
        v = [w for m, w, a in after if lo <= m < hi]
        if v:
            print('   %2d-%2d min after: n %2d  W median %.3f  min %.3f  under the floor %d' % (
                lo, hi, len(v), np.median(v), min(v), sum(x < floor for x in v)))
    last_bad = max([m for m, w, a in after if w < floor], default=None)
    print('   last frame under the floor at %s min after the stop' % ('none' if last_bad is None else '%.1f' % last_bad))


a1 = [r for r in slim if r['tag'] == 'a1']
a2 = [r for r in slim if r['tag'] == 'a2']
day = '2026-12-11'
report('day 2 a1 (scarab, 59 824)', a1, [r for r in a1 if r['t_ms'] < ts(day, '12:03:15')], ts(day, '12:08:35'),
       ts(day, '12:03:15'))
report('day 2 a2 (scarab, 59 824)', a2, [r for r in a2 if r['t_ms'] < ts(day, '13:08:13')], ts(day, '13:13:13'),
       ts(day, '13:08:13'))
probes = [r for r in slim if r['tag'].startswith('nfurn') or r['tag'].startswith('nctl')]
ctl = [r for r in probes if r['tag'].startswith('nctl') and int(r['tag'].split(':')[2]) <= 9]
nf = [r for r in probes if r['tag'].startswith('nfurn')]
report('night 2 probes (scarab, 56 500)', nf, ctl, ts(day, '01:39:31'), ts(day, '01:34:31'))
