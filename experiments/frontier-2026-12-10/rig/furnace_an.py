"""Stillness through a furnace start: the series of furnace.py, group by group.

    python furnace_an.py <tag> <out.json>

Per group of the series: the middle of its capture (the host's journal), the thermostat's equipment state
at that time (furnace.py's log), the single-member signal power in B1 and B2 over the series' mean
(single.py's unit: the cross-spectrum of one member's two green lattices on tiles that hold in-focus
detail, free of drift between members), and the largest displacement of a member from the group's first
(still.py's measured member offsets). Then the mean of the groups before the heater was restored against
the groups with the furnace running, with a standard error over groups, and a linear trend fitted to the
furnace-off groups alone (a drift of focus or of the scene shows there first).

How it can be fooled: one transition on one night; the furnace's fan may run before or after the state
says so; the lens or the subject may drift for reasons of their own (the trend line is the guard); the
furnace-on groups all come after the furnace-off groups.
"""
import json
import pathlib
import sys

import numpy as np

import single
import still

tag, out = sys.argv[1], sys.argv[2]
recs = still.load(tag)
S, A, C = single.lat(tag)
Q = still.summarise(recs)
Sq, Nq, Lq, Cq = Q[0], Q[1], Q[2], Q[3]
ok = (Cq.max(0) == 0) & (C.max(0) == 0) & (Lq.mean(0) > 300) & (Sq[..., 0].min(0) > 8 * np.maximum(Nq[..., 0].mean(0), 1e-12))
per = S[:, ok].sum(1)
per = per / per.mean(0)

folder = [x for x in json.loads(still.CAPS.read_text())['captures'] if x['tag'] == tag][-1]['folder']
times = []
for line in (pathlib.Path(folder) / 'events.jsonl').open(encoding='utf-8'):
    if line.strip():
        e = json.loads(line)
        if e['event'] == 'capture_buffered':
            times.append(e['unix_ms'])
times = np.array(times, float)
ngroups = len(per)
# the journal has one capture_buffered per group, at the group's end; a group lasts the series' period
assert len(times) == ngroups, (len(times), ngroups)
period = float(np.median(np.diff(times)))
mid = times - period / 2
times = np.concatenate([[times[0] - period], times])

log = [json.loads(l) for l in open('C:/strehl-scratch/frontier/rig/%s-thermostat.jsonl' % tag)]
restore_ms = [r['unix_ms'] for r in log if r.get('note') == 'heater restore'][0]
reads = [(r['unix_ms'], r['state']) for r in log if r.get('state') is not None]


def state_at(t):
    before = [s for (u, s) in reads if u <= t]
    return before[-1] if before else None


worst_all = Q[5]          # still.summarise: per group, the largest residual of a member from its nominal place, px


states = [state_at(t) for t in mid]
print('tiles', int(ok.sum()), 'groups', ngroups, 'heater restored at +%.0f s' % ((restore_ms - times[0]) / 1000))
rows = []
for g in range(ngroups):
    w = float(worst_all[g])
    rows.append({'group': g, 't_s': (mid[g] - times[0]) / 1000, 'state': states[g], 'b1': float(per[g, 0]), 'b2': float(per[g, 1]), 'worst_member_px': w})
    print('group %2d  t %5.0f s  furnace %s  B1 %.3f  B2 %.3f  worst member %.2f px' % (g, rows[-1]['t_s'], states[g], per[g, 0], per[g, 1], w))
off = np.array([i for i in range(ngroups) if mid[i] < restore_ms - 8000])
on = np.array([i for i in range(ngroups) if mid[i] > restore_ms + 8000 and states[i] not in (0, None)])
after = np.array([i for i in range(ngroups) if mid[i] > restore_ms + 8000 and states[i] == 0], int)
res = {'tag': tag, 'tiles': int(ok.sum()), 'rows': rows}
for name, idx in (('furnace off (before the restore)', off), ('furnace on', on), ('furnace stopped again', after)):
    if len(idx) < 2:
        print(name, ': groups', len(idx))
        continue
    m = per[idx].mean(0)
    se = per[idx].std(0, ddof=1) / np.sqrt(len(idx))
    res[name] = {'groups': int(len(idx)), 'b1': [float(m[0]), float(se[0])], 'b2': [float(m[1]), float(se[1])]}
    print('%-34s groups %2d  B1 %.4f +- %.4f  B2 %.4f +- %.4f  sd of a group B1 %.4f B2 %.4f' % (
        name, len(idx), m[0], se[0], m[1], se[1], per[idx, 0].std(ddof=1), per[idx, 1].std(ddof=1)))
if len(off) >= 4 and len(on) >= 4:
    r = per[on].mean(0) / per[off].mean(0)
    se = r * np.sqrt((per[on].std(0, ddof=1) ** 2 / len(on)) / per[on].mean(0) ** 2 + (per[off].std(0, ddof=1) ** 2 / len(off)) / per[off].mean(0) ** 2)
    res['on_over_off'] = {'b1': [float(r[0]), float(se[0])], 'b2': [float(r[1]), float(se[1])]}
    print('furnace on over furnace off: B1 %.4f +- %.4f   B2 %.4f +- %.4f' % (r[0], se[0], r[1], se[1]))
    t = (mid[off] - mid[off].mean()) / 60000.0
    for k, b in enumerate(('B1', 'B2')):
        slope = float(np.polyfit(t, per[off, k], 1)[0])
        print('trend inside the furnace-off groups, %s: %+.4f per minute' % (b, slope))
        res['off_trend_per_min_' + b] = slope
for name, idx in (('furnace off', off), ('furnace on', on)):
    if len(idx):
        print('%s: worst member residual, median %.2f px, largest %.2f px' % (name, np.median(worst_all[idx]), worst_all[idx].max()))
        res.setdefault('worst_member_px', {})[name] = [float(np.median(worst_all[idx])), float(worst_all[idx].max())]
# the furnace-off groups after the move has settled (the first three groups rise), against the first six
# furnace-on groups and the rest
settled = off[off >= 3]
early, late = on[:6], on[6:]
for name, idx in (('furnace off, groups 3 on', settled), ('furnace on, first six groups', early), ('furnace on, later', late)):
    m = per[idx].mean(0)
    se = per[idx].std(0, ddof=1) / np.sqrt(len(idx))
    res[name] = {'groups': int(len(idx)), 'b1': [float(m[0]), float(se[0])], 'b2': [float(m[1]), float(se[1])]}
    print('%-30s groups %2d  B1 %.4f +- %.4f  B2 %.4f +- %.4f' % (name, len(idx), m[0], se[0], m[1], se[1]))
for name, idx in (('first six', early), ('later', late)):
    r = per[idx].mean(0) / per[settled].mean(0)
    print('furnace on (%s) over furnace off (settled): B1 %.3f  B2 %.3f' % (name, r[0], r[1]))
    res['on_%s_over_off_settled' % name.replace(' ', '_')] = [float(r[0]), float(r[1])]
pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')
