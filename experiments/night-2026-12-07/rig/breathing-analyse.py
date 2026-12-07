"""GA5: the lens's magnification against focus position, from a stopped-down sweep, against a stack's fitted track.

  python breathing-analyse.py <sweep index.json> <out.json> [<warpmap> <stack folder> <name>] ...

The sweep (green-scarab-quality-2026-12-04/rig/breathing-sweep.py) is single shots at f/22 across the
plan, then the first position again. Each neighbouring pair is registered (measure.register on tiles
where BOTH frames carry fine structure: at f/22 neighbouring frames share most of the subject in
focus); the similarity's scale is the magnification of the higher position against the lower. The
cumulative log-scale against position is the breathing curve. The repeat of the first position,
taken last, gives the scale drift over the sweep's time; it is removed as a rate per second (ARGUED:
linear over a few minutes of a warm camera).

Controls: the planted similarity on the first frame reads back; the repeat's residual rms is the
noise floor of a same-focus pair.

A stack's fitted track comes from its warp sidecar (`strehl-warpmap 1`; placement a = scale e^{i rot},
reference -> frame) and the manifest's focus positions (one placement per plane). GA5's gate: over
every window of 15 planes, the track's mean scale rate (ppm per plane) agrees with the sweep's
(interpolated to the stack's positions, ppm per plane) within 10 ppm per plane.
"""
import json
import pathlib
import struct
import sys

import numpy as np

import measure as M

index = json.loads(pathlib.Path(sys.argv[1]).read_text())
out = pathlib.Path(sys.argv[2])
stacks = [sys.argv[i:i + 3] for i in range(3, len(sys.argv), 3)]


def frame(row):
    fr = M.frames_of(row['folder'])
    assert len(fr) == 1, (row['folder'], len(fr))
    return M.luma(M.load(row['folder'], fr[0][1]))


main = [r for r in index if not r.get('note')]
repeat = [r for r in index if r.get('note')]
pairs = []
prev = frame(main[0])
first = prev
tiles0 = M.pick_tiles(first)
control = M.control(first, tiles0)
print('control', control['read'], flush=True)
for a, b in zip(main, main[1:]):
    cur = frame(b)
    tiles = M.pick_tiles(prev, other=cur)
    fit, _ = M.register(prev, cur, tiles)
    dz = b['position'] - a['position']
    pairs.append({'from': a['position'], 'to': b['position'], 'dt_s': b['started'] - a['started'],
                  **{k: round(v, 4) for k, v in fit.items()}, 'ppm_per_unit': round(fit['scale_ppm'] / dz, 4)})
    print(pairs[-1]['from'], pairs[-1]['to'], 'scale %.1f ppm (%.2f / unit), resid %.3f px, tiles %d'
          % (fit['scale_ppm'], fit['scale_ppm'] / dz, fit['resid_rms'], fit['tiles']), flush=True)
    prev = cur
drift = None
if repeat:
    rep = frame(repeat[0])
    fit, _ = M.register(first, rep, tiles0)
    dt = repeat[0]['started'] - main[0]['started']
    drift = {'dt_s': dt, **{k: round(v, 4) for k, v in fit.items()}, 'scale_ppm_per_s': fit['scale_ppm'] / dt}
    print('repeat of the first position after %.0f s:' % dt, drift, flush=True)
pos = np.array([main[0]['position']] + [p['to'] for p in pairs], float)
t = np.array([r['started'] for r in main], float)
cum = np.concatenate([[0.0], np.cumsum([p['scale_ppm'] for p in pairs])])
cum_corr = cum - (drift['scale_ppm_per_s'] * (t - t[0]) if drift else 0.0)
res = {'control': control, 'pairs': pairs, 'drift': drift,
       'curve': {'position': pos.tolist(), 'scale_ppm': np.round(cum, 2).tolist(),
                 'scale_ppm_drift_removed': np.round(cum_corr, 2).tolist(), 'started_s': t.tolist()},
       'mean_ppm_per_unit': round(float((cum_corr[-1] - cum_corr[0]) / (pos[-1] - pos[0])), 4),
       'stacks': {}}
print('mean ppm per unit, drift removed:', res['mean_ppm_per_unit'], flush=True)


def read_map(path):
    rows = {}
    for line in open(path):
        if not line[:1].isdigit():
            continue
        f = line.split('#')[0].split()
        if f[1] != 'placed':
            continue
        are, aim = (struct.unpack('>d', bytes.fromhex(h))[0] for h in f[2:4])
        rows[int(f[0])] = np.hypot(are, aim)
    return rows


for path, folder, name in stacks:
    man = json.loads((pathlib.Path(folder) / 'manifest.json').read_text())
    fp = np.array(man['focus_positions'], float)
    m = read_map(path)
    k = np.array(sorted(m))
    assert len(fp) >= k.max() + 1, (len(fp), k.max())
    ls = np.array([np.log(m[i]) * 1e6 for i in k])  # ppm
    z = fp[k]
    sweep_at = np.interp(z, pos, cum_corr)
    rate_track = np.diff(ls) / np.diff(k)
    rate_sweep = np.diff(sweep_at) / np.diff(k)
    W = 15
    windows = []
    for s in range(0, len(k) - W):
        a, b = s, s + W
        tr = (ls[b] - ls[a]) / (k[b] - k[a])
        sw = (sweep_at[b] - sweep_at[a]) / (k[b] - k[a])
        windows.append({'planes': [int(k[a]), int(k[b])], 'track_ppm_per_plane': round(float(tr), 2),
                        'sweep_ppm_per_plane': round(float(sw), 2), 'difference': round(float(tr - sw), 2)})
    worst = max(windows, key=lambda w: abs(w['difference'])) if windows else None
    res['stacks'][name] = {'map': path, 'folder': folder, 'planes': int(len(k)),
                           'track_total_ppm': round(float(ls[-1] - ls[0]), 1),
                           'sweep_total_ppm_same_span': round(float(sweep_at[-1] - sweep_at[0]), 1),
                           'track_mean_ppm_per_plane': round(float(np.mean(rate_track)), 2),
                           'sweep_mean_ppm_per_plane': round(float(np.mean(rate_sweep)), 2),
                           'windows_15': windows, 'worst_window': worst,
                           'gate_10ppm_per_plane': bool(all(abs(w['difference']) <= 10 for w in windows)),
                           'track_ppm': np.round(ls - ls[0], 2).tolist(), 'positions': z.tolist()}
    print(name, 'track total %.0f ppm, sweep %.0f ppm; worst 15-plane window %s; gate %s'
          % (ls[-1] - ls[0], sweep_at[-1] - sweep_at[0], worst, res['stacks'][name]['gate_10ppm_per_plane']), flush=True)
out.write_text(json.dumps(res, indent=1))
