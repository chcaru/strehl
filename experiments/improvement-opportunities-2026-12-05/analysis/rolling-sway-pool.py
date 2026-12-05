"""Pool the per-group glint centroids of rolling-sway.py: how fast, and at what frequency?

  python rolling-sway-pool.py <rolling-sway.json> <out.json>

For each highlight group the four members' glint centroids are compared with the glint's mean over
the members (so a glint's own shape and sampling bias cancel). What is left per member is a
function of the row only if it is motion during the readout:

    u_m(row) = offset_m + velocity_m * tau                     (linear model)
    u_m(row) = offset_m + A_m cos(w tau) + B_m sin(w tau)      (one frequency, per member phase)

with tau = row / frame height, between -0.5 and 0.5, i.e. time in units of the readout.

Reported:
  * the rms over members of velocity_m (px per readout) per axis, with the same fit against the
    column as the control (motion cannot depend on the column);
  * the fraction of the row-dependent variance explained against w (radians per readout), for the
    row and for the column control; the best w and, for a readout of 0.1 s (published for this
    sensor, not measured here), the frequency it would be;
  * a planted check: the measured centroids with a synthetic 0.3 px, w = 6 rad motion of random
    phase per member added along the rows must return w and the amplitude;
  * each group's rms velocity against its time in the stack.
"""
import json
import pathlib
import sys

import numpy as np

recs = json.load(open(sys.argv[1]))
out = sys.argv[2]
base = sys.argv[1].replace('.json', '')
H, W = 6336, 9504
groups = []
for r in recs:
    p = pathlib.Path('%s-%03d.npz' % (base, r['frame']))
    if not p.exists():
        continue
    d = np.load(p)
    okm = d['ok'].all(0)
    cen = d['cen'][:, okm]                      # members, glints, 2
    u = cen - cen.mean(0, keepdims=True)        # per glint, relative to its mean over members
    u = u - np.median(u, 1, keepdims=True)      # remove each member's common offset
    keep = (np.abs(u) < 1.0).all((0, 2))
    groups.append({'frame': r['frame'], 'focus': r['focus'], 'u': u[:, keep],
                   'ty': (d['y'][okm][keep] - H / 2) / H, 'tx': (d['x'][okm][keep] - W / 2) / H,
                   'unix_ms': r.get('member_unix_ms', [None])[0]})
print('groups', len(groups), 'glints', sum(g['u'].shape[1] for g in groups))


def linear(g, coord):
    t = g[coord]
    A = np.stack([np.ones_like(t), t], 1)
    v = []
    for m in range(g['u'].shape[0]):
        sol, *_ = np.linalg.lstsq(A, g['u'][m], rcond=None)        # 2 x (y, x)
        v.append(sol[1])
    return np.array(v)                                              # members, 2: slope of y and of x displacement


def sse_at(w, coord, plant=None):
    """Sum over groups, members and axes of the residual after offset + one frequency, and the total."""
    tot = np.zeros(2)
    res = np.zeros(2)
    for g in groups:
        t = g[coord]
        u = g['u'] if plant is None else plant[id(g)]
        A = np.stack([np.ones_like(t), np.cos(w * t), np.sin(w * t)], 1) if w > 0 else np.stack([np.ones_like(t), t], 1)
        for m in range(u.shape[0]):
            y = u[m] - u[m].mean(0)
            sol, *_ = np.linalg.lstsq(A, y, rcond=None)
            r = y - A @ sol
            tot += (y ** 2).sum(0)
            res += (r ** 2).sum(0)
    return tot, res


result = {'groups': len(groups)}
vr = np.array([linear(g, 'ty') for g in groups])                    # groups, members, 2
vc = np.array([linear(g, 'tx') for g in groups])
result['velocity_rms_px_per_readout'] = {
    'rows': {'y': round(float(np.sqrt((vr[:, :, 0] ** 2).mean())), 3), 'x': round(float(np.sqrt((vr[:, :, 1] ** 2).mean())), 3)},
    'columns_control': {'y': round(float(np.sqrt((vc[:, :, 0] ** 2).mean())), 3), 'x': round(float(np.sqrt((vc[:, :, 1] ** 2).mean())), 3)}}
result['per_group'] = [{'frame': g['frame'], 'focus': g['focus'], 'glints': int(g['u'].shape[1]), 'unix_ms': g['unix_ms'],
                        'vy_rms': round(float(np.sqrt((v[:, 0] ** 2).mean())), 3), 'vx_rms': round(float(np.sqrt((v[:, 1] ** 2).mean())), 3),
                        'vy_members': [round(float(a), 3) for a in v[:, 0]]}
                       for g, v in zip(groups, vr)]
# joint fit on rows and columns for the groups with many glints: row terms are time, column terms are not
rich = [g for g in groups if g['u'].shape[1] >= 400]
terms = {'row_to_y': [], 'row_to_x': [], 'col_to_y': [], 'col_to_x': [], 'se_row': [], 'se_col': []}
for g in rich:
    A = np.stack([np.ones_like(g['ty']), g['ty'], g['tx']], 1)
    cov = np.linalg.inv(A.T @ A)
    for m in range(g['u'].shape[0]):
        sol, *_ = np.linalg.lstsq(A, g['u'][m], rcond=None)
        r = g['u'][m] - A @ sol
        sd = 1.4826 * np.median(np.abs(r), 0)
        terms['row_to_y'].append(sol[1, 0]); terms['row_to_x'].append(sol[1, 1])
        terms['col_to_y'].append(sol[2, 0]); terms['col_to_x'].append(sol[2, 1])
        terms['se_row'].append(np.sqrt(cov[1, 1]) * sd.mean()); terms['se_col'].append(np.sqrt(cov[2, 2]) * sd.mean())
rms = lambda v: round(float(np.sqrt(np.mean(np.square(v)))), 3)
result['joint_fit_groups_with_400_glints'] = {
    'groups': len(rich), 'members': len(terms['row_to_y']),
    'rms_px_per_frame_height': {k: rms(v) for k, v in terms.items() if not k.startswith('se')},
    'typical_error': {'row': rms(terms['se_row']), 'col': rms(terms['se_col'])},
    'note': 'slopes are per member against the mean of the four members; a column is as long as 1.5 frame heights'}
print(json.dumps(result['joint_fit_groups_with_400_glints'], indent=1))
ws = np.concatenate([[0.0], np.arange(0.4, 14.01, 0.4)])
scan = {'w_rad_per_readout': [round(float(w), 2) for w in ws], 'rows_y': [], 'rows_x': [], 'columns_y': [], 'columns_x': []}
for w in ws:
    tot, res = sse_at(w, 'ty')
    scan['rows_y'].append(round(float(1 - res[0] / tot[0]), 5))
    scan['rows_x'].append(round(float(1 - res[1] / tot[1]), 5))
    tot, res = sse_at(w, 'tx')
    scan['columns_y'].append(round(float(1 - res[0] / tot[0]), 5))
    scan['columns_x'].append(round(float(1 - res[1] / tot[1]), 5))
result['explained_fraction'] = scan
best = int(np.argmax(scan['rows_y'][1:])) + 1
result['best_w_rows_y'] = scan['w_rad_per_readout'][best]
result['best_w_frequency_hz_if_readout_0p1s'] = round(scan['w_rad_per_readout'][best] / (2 * np.pi * 0.1), 2)
# planted check
rng = np.random.default_rng(4)
PLANT_W = 6.0
plant = {}
for g in groups:
    u = g['u'].copy()
    for m in range(u.shape[0]):
        ph = rng.uniform(0, 2 * np.pi)
        u[m, :, 0] += 0.3 * np.cos(PLANT_W * g['ty'] + ph)
    plant[id(g)] = u
pl = []
for w in ws[1:]:
    tot, res = sse_at(w, 'ty', plant)
    pl.append(1 - res[0] / tot[0])
result['planted'] = {'w': PLANT_W, 'amplitude_px': 0.3, 'best_w_read': round(float(ws[1:][int(np.argmax(pl))]), 2),
                     'explained_at_best': round(float(max(pl)), 4)}
json.dump(result, open(out, 'w'), indent=1)
print(json.dumps({k: v for k, v in result.items() if k not in ('per_group', 'explained_fraction')}, indent=1))
print('w      rows_y  rows_x  cols_y  cols_x')
for i, w in enumerate(scan['w_rad_per_readout']):
    print('%5.1f  %.4f  %.4f  %.4f  %.4f' % (w, scan['rows_y'][i], scan['rows_x'][i], scan['columns_y'][i], scan['columns_x'][i]))
for g in result['per_group']:
    print(g['frame'], g['focus'], g['glints'], g['vy_rms'], g['vx_rms'], g['vy_members'])
