"""The sensor's hot photosites as a thermometer, across both warm-up arms (replaces warm-analyse's sites).

  python hot.py <series.jsonl> <out.json> <label> [<label> ...]

The butterfly leaves little unlit ground (about 2-5 % of the frame), and a selection made frame by
frame (warm-analyse.py: over 8 DN and isolated in three 4 s frames) kept 5 sites, too few to read.
Here every 4 s thermometer frame of every arm is read once; the excess over the same-colour 9 x 9
mean is kept on the ground (the darkest 5 % by a 65 px mean of the first arm's first base frame,
shrunk by 20 px). Sites: isolated (3 x the four nearest same-colour neighbours) in the MEAN excess
over all frames, and over 4 DN there -- an average over 28+ frames, so noise no longer picks them.
Per frame: the mean and median excess over the sites; the same over sites displaced 6 px (control,
must stay near 0); the ground's level. Laws per arm: the mean excess against minutes on.
"""
import json
import sys

import numpy as np

import measure as M

series, out = sys.argv[1], sys.argv[2]
labels = sys.argv[3:]
rows = [json.loads(line) for line in open(series)]
probes = [(lab, r) for lab in labels for r in sorted((r for r in rows if r.get('event') == 'probe' and r.get('label') == lab),
                                                       key=lambda r: r['k'])]
first = probes[0][1]
fr = M.frames_of(first['folder'])
ground = M.ground_mask(M.load(first['folder'], fr[1][1])['cfa'], share=5.0)
H, W = ground.shape
gy, gx = np.nonzero(ground)
print('ground share', round(float(ground.mean()), 4), flush=True)
vals, levels = [], []
for lab, r in probes:
    fr = M.frames_of(r['folder'])
    d = M.load(r['folder'], fr[0][1])
    e = M.excess(d['cfa'])
    vals.append(e[gy, gx].astype(np.float32))
    levels.append(float(d['cfa'][ground].mean()))
    print(lab, r['k'], flush=True)
vals = np.array(vals)
mean = np.zeros((H, W), np.float32)
mean[gy, gx] = vals.mean(0)
iso = M.isolated(mean, 3.0)
pick = iso[gy, gx] & (vals.mean(0) > 4.0)
# a control site 6 px away, itself on the ground and not picked
idx = np.full((H, W), -1, np.int64)
idx[gy, gx] = np.arange(len(gy))
sy, sx = gy[pick], gx[pick]
ok = (sy + 6 < H) & (sx + 6 < W)
sy, sx = sy[ok], sx[ok]
ci = idx[sy + 6, sx + 6]
ok = ci >= 0
si = idx[sy[ok], sx[ok]]
ci = ci[ok]
ok = ~pick[ci]
si, ci = si[ok], ci[ok]
print('sites', len(si), flush=True)
res = {'ground_share': round(float(ground.mean()), 4), 'sites': int(len(si)), 'arms': {}}
for i, (lab, r) in enumerate(probes):
    v, c = vals[i, si], vals[i, ci]
    res['arms'].setdefault(lab, []).append({'k': r['k'], 'minutes_on': r['minutes_on'], 'hot_mean_dn': round(float(v.mean()), 3),
                                            'hot_median_dn': round(float(np.median(v)), 3),
                                            'hot_se_dn': round(float(v.std() / np.sqrt(len(v))), 3),
                                            'control_mean_dn': round(float(c.mean()), 3), 'ground_level_dn': round(levels[i], 3)})
for lab, rr in res['arms'].items():
    t = np.array([x['minutes_on'] for x in rr])
    h = np.array([x['hot_mean_dn'] for x in rr])
    p = np.polyfit(t, h, 1)
    res.setdefault('lines', {})[lab] = {'per_min': round(float(p[0]), 4), 'at_0': round(float(p[1]), 3),
                                        'first': rr[0]['hot_mean_dn'], 'last': rr[-1]['hot_mean_dn']}
    print(lab, [x['hot_mean_dn'] for x in rr], 'control', [x['control_mean_dn'] for x in rr], flush=True)
json.dump(res, open(out, 'w'), indent=1)
