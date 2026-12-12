"""Lane frame-blur: frames at one fixed position over time, against a still reference (the cause; not the detector).

  python fb_series.py <rows.jsonl.gz> --tau <tau>

Series (all at one focus position, the same scene):
- day 2's settle series a1 and a2 (single 1 s frames every 20 s; furnace released and held as rig-day2.md states);
- night 2's probes (one 1 s four-shot group a minute): `nctl` (heater off throughout) and `nfurn` (H1 held, R running,
  H2 held again).
Reference: the median, per tile and sector, of the frames before the release (a1, a2) or of the H1 groups (nfurn) or
of the control's probes 0-9 (nctl). Witness tiles: the 16 strongest reference tiles with no clipped site in any frame
of the series. Per frame: q_k = median over witness tiles of P_k / P_ref,k, as amplitude, for the four sectors (x, 45,
y, 135). `lost` = the sector with the lowest q; `aniso` = sqrt(min q / max q).
Also the detector's verdict on each frame from its own group (fb_detect; for a1/a2 the pseudo-groups of four
consecutive frames).
"""
import collections
import datetime
import gzip
import json
import sys

import numpy as np

import fb_detect as fd

AX = ['x', '45', 'y', '135']
args = sys.argv[1:]
tau = float(args[args.index('--tau') + 1])
rows = fd.load([args[0]])
for r in rows:
    r['tier'] = 'base'
groups = fd.groups_of(rows)
verdict = {}
for key, mem in groups.items():
    d = fd.detector(mem, 'sec')
    for i, m in enumerate(mem):
        verdict[m['frame'] + m['stack']] = None if d is None else (d['s'][i], d['axis'][i])

EVENTS = {  # local clock times from rig-day2.md (2026-12-11)
    'a1': [('release', '12:03:15'), ('held', '12:08:35')],
    'a2': [('release', '13:08:13'), ('held', '13:13:13')],
}


def hms(ms):
    return datetime.datetime.fromtimestamp(ms / 1000).strftime('%H:%M:%S')


def series(name, rs, ref_sel):
    rs = sorted(rs, key=lambda r: (r['t_ms'], r['member']))
    ref = [r for r in rs if ref_sel(r)]
    P = np.array([r['sec'] for r in rs], float)
    R = np.median(np.array([r['sec'] for r in ref], float), axis=0)
    clip = np.array([r['clip'] for r in rs], float).max(0)
    G = R.sum(1)
    idx = np.where(clip <= 0)[0]
    idx = idx[np.argsort(-G[idx])][:16]
    q = np.sqrt(np.median(P[:, idx, :] / R[None, idx, :], axis=1))
    return rs, q, len(ref)


def report(name, rs, q, nref, label):
    print('== %s: %d frames, reference %d frames' % (name, len(rs), nref))
    print('   %-8s %-14s %6s %6s %6s %6s  %-4s %6s | detector' % ('time', 'phase', 'x', '45', 'y', '135', 'lost',
                                                                   'aniso'))
    for r, v in zip(rs, q):
        d = verdict.get(r['frame'] + r['stack'])
        dv = '-' if d is None else ('%.3f %s%s' % (d[0], AX[d[1]], ' FLAG' if d[0] < tau else ''))
        print('   %-8s %-14s %6.3f %6.3f %6.3f %6.3f  %-4s %6.3f | %s' % (
            hms(r['t_ms']), label(r), v[0], v[1], v[2], v[3], AX[int(np.argmin(v))], float(v.min() / v.max()), dv))


by = collections.defaultdict(list)
for r in rows:
    by[r['tag'].split(':')[0]].append(r)
for name in ('a1', 'a2'):
    if name not in by:
        continue
    ev = EVENTS[name]
    day = datetime.datetime.fromtimestamp(by[name][0]['t_ms'] / 1000).strftime('%Y-%m-%d')
    rel = datetime.datetime.strptime(day + ' ' + ev[0][1], '%Y-%m-%d %H:%M:%S').timestamp() * 1000
    hld = datetime.datetime.strptime(day + ' ' + ev[1][1], '%Y-%m-%d %H:%M:%S').timestamp() * 1000

    def label(r, rel=rel, hld=hld):
        t = r['t_ms']
        if t < rel:
            return 'still'
        if t < hld:
            return 'running %+.0fs' % ((t - rel) / 1000)
        return 'after +%.1fmin' % ((t - hld) / 60000)
    rs, q, n = series(name, by[name], lambda r, rel=rel: r['t_ms'] < rel)
    report(name, rs, q, n, label)
for name, refp in (('nctl', lambda r: int(r['tag'].split(':')[2]) <= 9), ('nfurn', lambda r: r['tag'].split(':')[1] == 'H1')):
    if name not in by:
        continue
    rs, q, n = series(name, by[name], refp)
    report(name, rs, q, n, lambda r: '%s p%s m%d' % (r['tag'].split(':')[1], r['tag'].split(':')[2], r['member']))
