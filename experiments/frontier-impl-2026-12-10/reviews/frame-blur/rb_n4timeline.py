"""Review of rig night 4: every scored frame against the thermostat's own reads, from the lane's per-frame rows.

  python rb_n4timeline.py <lane score dir> <thermostat.jsonl> <C7 null min> [<window min> ...]

The event-shift test is run for each window (default 12 min) and leaves out shifts within 15 min of none (those are
the same hypothesis, not a null).

Per frame (the lane's rows: its group's capture time, Qa against C7's first group where the lane scored it, else
against n1): the furnace state of the last thermostat read before it (state 1 = equipment running) and the minutes
since the last read that showed it running. A frame is "soft" against C7 under a line; for blocks scored only against
n1 (A, C1 to C7), against n1 relative to C7's own reading against n1 (C7 median 0.917, minimum 0.896).
Then: block verdicts under several lines; soft frames more than 12 min after the last running read; still frames
with the furnace running; and an event-shift test: the three running periods moved together by a common offset
(circularly over the night's frame span, 1 min steps), counting how often frames within 12 min after a running
period are as cleanly the soft ones as observed.
"""
import json
import pathlib
import sys

import numpy as np

ldir, tpath, null_min = pathlib.Path(sys.argv[1]), sys.argv[2], float(sys.argv[3])
WINDOWS = [float(v) for v in sys.argv[4:]] or [12.0]
C7, N1 = 'Qa_stack-1797160264562-33580', 'Qa_stack-1797077710177-12054'
order = ['A', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'A2_1', 'B_1', 'BL1', 'A3_1', 'Fon1', 'Foff1', 'Foff2',
         'Foff3', 'Foff4', 'Foff5', 'Foff6', 'Foff7', 'D_1', 'Fon2_1', 'E_1']
reads = [json.loads(l) for l in open(tpath)]
rt = np.array([r['unix_ms'] for r in reads]) / 1000.0
rs = np.array([r['state'] for r in reads])
frames = []
for tag in order:
    p = ldir / ('%s.json' % tag)
    if not p.exists():
        continue
    for r in json.load(open(p))['rows']:
        t = r['t_ms'] / 1000.0
        i = np.searchsorted(rt, t) - 1
        on = rs[:i + 1] == 1
        last_on = rt[:i + 1][on].max() if on.any() else None
        if C7 in r:
            q, kind = r[C7], 'C7'
        else:
            q, kind = r[N1] / 0.917, 'n1/0.917'
        frames.append(dict(block=tag, t=t, state=int(rs[i]), since=None if last_on is None else (t - last_on) / 60,
                           q=q, kind=kind))
print('frames', len(frames), '; C7 self-null minimum (this review):', null_min)
print('%-7s %-9s %5s %8s %8s | share soft under 0.95 / 0.96 / 0.97 / null %.3f / 0.98' % (
    'block', 'against', 'n', 'median', 'min since', null_min))
for tag in order:
    f = [x for x in frames if x['block'] == tag]
    if not f:
        continue
    q = np.array([x['q'] for x in f])
    s = [x['since'] for x in f if x['since'] is not None]
    print('%-7s %-9s %5d %8.3f %8s | %.2f / %.2f / %.2f / %.2f / %.2f' % (
        tag, f[0]['kind'], len(f), np.median(q), '%.1f' % min(s) if s else '-', (q < 0.95).mean(), (q < 0.96).mean(),
        (q < 0.97).mean(), (q < null_min).mean(), (q < 0.98).mean()))
far = [x for x in frames if x['state'] == 0 and (x['since'] is None or x['since'] > 12) and x['q'] < 0.97]
print('soft (under 0.970) with the furnace idle and more than 12 min since a running read: %d of %d such frames; by block %s'
      % (len(far), sum(1 for x in frames if x['state'] == 0 and (x['since'] is None or x['since'] > 12)),
         {b: sum(1 for x in far if x['block'] == b) for b in order if any(x['block'] == b for x in far)}))
onstill = [x for x in frames if x['state'] == 1 and x['q'] >= 0.97]
print('still (0.970 or more) with the last read showing the furnace running: %d of %d' % (
    len(onstill), sum(1 for x in frames if x['state'] == 1)))
# event-shift test
ts = np.array([x['t'] for x in frames])
soft = np.array([x['q'] < 0.97 for x in frames])
runs = []
cur = None
for t, s in zip(rt, rs):
    if s == 1 and cur is None:
        cur = [t, t]
    elif s == 1:
        cur[1] = t
    elif cur is not None:
        runs.append((cur[0], t))
        cur = None
runs = [r for r in runs if r[1] > ts.min() - 15 * 60 and r[0] < ts.max()]
print('running periods overlapping the scored night (start, first idle read):',
      [(reads[int(np.searchsorted(rt, a))]['local'], reads[int(np.searchsorted(rt, b))]['local']) for a, b in runs])


def labels(offset, win=12.0):
    span0, span = ts.min() - 15 * 60, ts.max() - ts.min() + 15 * 60
    lab = np.zeros(len(ts), bool)
    for a, b in runs:
        a2 = span0 + ((a + offset - span0) % span)
        b2 = a2 + (b - a)
        lab |= (ts >= a2) & (ts <= b2 + win * 60)
    return lab


def score(lab):
    return float(((lab == soft).mean()))


span = ts.max() - ts.min() + 15 * 60
for win in WINDOWS:
    obs = score(labels(0.0, win))
    offs = [o for o in np.arange(60.0, span - 60, 60.0) if min(o, span - o) > 15 * 60]
    null = [score(labels(o, win)) for o in offs]
    print('window %4.1f min: agreement of "during or within the window after a running period" with "soft": %.3f; '
          'shifted (more than 15 min): median %.3f, max %.3f; at or above the observed: %d of %d' % (
              win, obs, np.median(null), max(null), sum(n >= obs for n in null), len(null)))
