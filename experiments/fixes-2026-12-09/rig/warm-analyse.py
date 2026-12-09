"""Walk, scale, focus creep and sensor warmth of one warm-up arm (warm.py), against time since switch-on.

  python warm-analyse.py <series.jsonl> <poll.jsonl> <label> <out.json> [sites.npz]

Per probe (k = 0, 1, ...; minutes since the camera's plug was switched on):
  - walk and scale: the 0.5 s frame registered against probe 0's (measure.register: 512 px tiles,
    phase of the cross-power, similarity about the frame centre). Control first: a planted similarity
    (150 ppm, 80 urad, 0.40 / -0.25 px) on probe 0's frame must read back.
  - thermometer: the 4 s frame's hot photosites on the unlit ground (excess over the mean of the
    same-colour 9 x 9 neighbourhood). Sites: hot (> 8 DN) in the first, middle and last 4 s frames of
    the FIRST arm analysed (saved to sites.npz and reused, so both arms read the same sites).
    Controls: sites 6 px away (not hot) must read zero; the ground's mean level is given beside it.
  - focus offset from the probe alone: its per-tile contrast against sweep 0's measured through-focus
    curves, linearly interpolated (measure.focus_offset_interp), flank tiles only (measure.flank_tiles).
    A single frame carries the lens's positioning scatter of that one move (about +-1 unit, see the
    dry check), so the sweeps' whole-curve fits are the primary focus measurement.
Per sweep (start, middle, end): each tile's best focus from its whole fitted curve; the change of best
focus against sweep 0, paired over tiles valid in both (median, its standard error).
Laws (scipy least squares): ty, tx and scale against t (minutes on) as a + b exp(-t / tau); focus as
a + b exp(-t / tau) and as a line. Power: the camera plug's mean watts per probe interval (poll.jsonl).
"""
import json
import pathlib
import sys
import time

import numpy as np
from scipy.optimize import curve_fit

import measure as M

series_path, poll_path, label, out = sys.argv[1], sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4])
sites_path = pathlib.Path(sys.argv[5]) if len(sys.argv) > 5 else M.RAWDIR.parent / 'sites.npz'
rows = [json.loads(line) for line in open(series_path)]
probes = sorted([r for r in rows if r.get('event') == 'probe' and r.get('label') == label], key=lambda r: r['k'])
sweeps = sorted([r for r in rows if r.get('event') == 'sweep' and r.get('label') == label], key=lambda r: r['k'])
start = next(r for r in rows if r.get('event') == 'arm-start' and r.get('label') == label)
t_on = start['t_on_unix']
T0 = time.time()


def say(*a):
    print('%6.0f s' % (time.time() - T0), *a, flush=True)


def probe_frames(r):
    fr = M.frames_of(r['folder'])
    assert len(fr) == 2, fr
    return fr[0][1], fr[1][1]  # 4 s thermometer first, 0.5 s base last


# ------------------------------------------------------------------ sweeps first (probes need sweep 0)
sweep_res = []
keep = None
contrast = None
fits = []
sweep_z, sweep_logP = [], []
for sw in sweeps:
    fr = M.frames_of(sw['folder'])
    z = np.array([f[0] for f in fr], float)
    P = []
    for f in fr:
        d = M.load(sw['folder'], f[1])
        g, delta = M.greens(d)
        if keep is None:
            keep = M.glint_keep([g])
            contrast = M.Contrast(g.shape[1:], delta, keep)
        c, lv = contrast.powers(g)
        P.append(c)
    P = np.array(P)  # F, ny, nx, nb
    band = P[..., 2] + P[..., 3]  # 0.06 to 0.15 cycles per px
    fit = M.fit_curves(z, band.reshape(len(z), -1))
    fits.append(fit)
    sweep_z.append(z)
    sweep_logP.append(np.log(np.maximum(band.reshape(len(z), -1), 1e-30)))
    sweep_res.append({'k': sw['k'], 'minutes_on': sw['minutes_on'], 'frames': len(z), 'valid_tiles': int(fit['valid'].sum()),
                      'fwhm_units_median': float(np.nanmedian(fit['fwhm'][fit['valid']])) if fit['valid'].any() else None})
    say('sweep', sw['k'], 'valid tiles', int(fit['valid'].sum()), 'fwhm', sweep_res[-1]['fwhm_units_median'])
for j in range(1, len(fits)):
    both = fits[0]['valid'] & fits[j]['valid']
    dz = (fits[j]['z0'] - fits[0]['z0'])[both]
    m = float(np.median(dz))
    se = float(1.2533 * 1.4826 * np.median(np.abs(dz - m)) / np.sqrt(max(len(dz), 1)))
    sweep_res[j].update({'best_focus_change_units': round(m, 3), 'se': round(se, 3), 'paired_tiles': int(both.sum()),
                         'q25_q75': [round(float(v), 2) for v in np.percentile(dz, [25, 75])] if len(dz) else None})
    say('sweep', j, 'best focus change', round(m, 2), '+-', round(se, 2), 'tiles', int(both.sum()))

# ------------------------------------------------------------------ probes
f0 = fits[0] if fits else None
P0 = probes[0]['positions'][0]
if f0 is not None:
    flank = M.flank_tiles(sweep_z[0], sweep_logP[0], P0)
# hot sites: chosen once (first arm analysed: hot in its first, middle and last 4 s frames), reused for
# the other arm so both read the same sites
ground = M.ground_mask(M.load(probes[0]['folder'], probe_frames(probes[0])[1])['cfa'])
if sites_path.exists():
    zs = np.load(sites_path)
    ys, xs = zs['ys'], zs['xs']
    say('sites reused', len(ys), 'chosen from', str(zs['chosen_from']))
else:
    cand = ground.copy()
    for i in sorted({0, len(probes) // 2, len(probes) - 1}):
        e = M.excess(M.load(probes[i]['folder'], probe_frames(probes[i])[0])['cfa'])
        cand &= (e > 8.0) & M.isolated(e)
        del e
    ys, xs = np.nonzero(cand)
    H, W = ground.shape
    ok = (ys + 6 < H) & (xs + 6 < W)
    ys, xs = ys[ok], xs[ok]
    ok = ground[ys + 6, xs + 6] & ~cand[ys + 6, xs + 6]
    ys, xs = ys[ok], xs[ok]
    np.savez(sites_path, ys=ys, xs=xs, chosen_from=label)
    say('sites chosen', len(ys))
ref = tiles = None
ctl = None
probe_rows = []
for r in probes:
    th_name, base_name = probe_frames(r)
    db = M.load(r['folder'], base_name)
    lum = M.luma(db)
    row = {'k': r['k'], 'minutes_on': r['minutes_on'], 'folder': r['folder']}
    if ref is None:
        ref = lum
        tiles = M.pick_tiles(ref)
        ctl = M.control(ref, tiles)
        say('control', json.dumps(ctl['read']))
        row.update({'ty': 0.0, 'tx': 0.0, 'scale_ppm': 0.0, 'rot_urad': 0.0})
    else:
        fit, _ = M.register(ref, lum, tiles)
        row.update({k: round(v, 4) for k, v in fit.items()})
    del lum
    if f0 is not None:
        g, _ = M.greens(db)
        c, _ = contrast.powers(g)
        lp = np.log(np.maximum((c[..., 2] + c[..., 3]).reshape(-1), 1e-30))
        dlt, se, n, edge = M.focus_offset_interp(sweep_z[0], sweep_logP[0], P0, lp, flank)
        row.update({'focus_from_probe_units': round(dlt, 3), 'focus_from_probe_se': round(se, 3), 'focus_tiles': n,
                    'focus_at_grid_edge': edge})
    del db
    if len(ys) == 0:
        # 2026-12-09: no unlit ground in view (PLA + razor fill the frame): no thermometer
        row.update({'hot_mean_dn': float('nan')})
        probe_rows.append(row)
        say('probe', r['k'], '%.1f min' % r['minutes_on'], {k: row.get(k) for k in ('ty', 'tx', 'scale_ppm', 'resid_rms', 'focus_from_probe_units')})
        continue
    dt = M.load(r['folder'], th_name)
    e = M.excess(dt['cfa'])
    row['th_ground_level_dn'] = round(float(dt['cfa'][ground].mean()), 3)
    hot, c = e[ys, xs], e[ys + 6, xs + 6]
    row.update({'hot_mean_dn': round(float(hot.mean()), 3), 'hot_median_dn': round(float(np.median(hot)), 3),
                'hot_p90_dn': round(float(np.percentile(hot, 90)), 2), 'control_mean_dn': round(float(c.mean()), 3)})
    del e
    probe_rows.append(row)
    say('probe', r['k'], '%.1f min' % r['minutes_on'], {k: row.get(k) for k in ('ty', 'tx', 'scale_ppm', 'resid_rms', 'focus_from_probe_units')})
    del dt

# ------------------------------------------------------------------ power and live view from the poller
poll = [json.loads(line) for line in open(poll_path)] if pathlib.Path(poll_path).exists() else []
poll = [p for p in poll if 'error' not in p]
end_rec = next((r for r in rows if r.get('event') == 'arm-end' and r.get('label') == label), None)
t_end = end_rec['unix'] if end_rec else time.time()
arm_poll = [p for p in poll if t_on <= p['unix'] <= t_end and p.get('camera_w') is not None]
w = np.array([p['camera_w'] for p in arm_poll]) if arm_poll else np.array([])
lv = [(p['unix'], p['preview_generation']) for p in arm_poll if p.get('preview_generation') is not None and not p.get('busy')]
gens = None
if len(lv) > 2:
    # live-view frames per second while idle: generation increments between consecutive idle polls
    rates = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(lv, lv[1:]) if 0 < b[0] - a[0] < 30 and b[1] >= a[1]]
    gens = {'idle_polls': len(lv), 'frames_per_s_median': round(float(np.median(rates)), 3) if rates else None}
for i, row in enumerate(probe_rows):
    a = t_on + 60 * (probe_rows[i - 1]['minutes_on'] if i else 0)
    b = t_on + 60 * row['minutes_on']
    seg = [p['camera_w'] for p in arm_poll if a <= p['unix'] < b]
    row['camera_w_mean_before'] = round(float(np.mean(seg)), 2) if seg else None


def law(t, y, name):
    t, y = np.asarray(t, float), np.asarray(y, float)
    res = {}
    try:
        f = lambda t, a, b, tau: a + b * np.exp(-t / tau)  # noqa: E731
        p, cov = curve_fit(f, t, y, p0=[y[-1], y[0] - y[-1] if y[0] != y[-1] else 1.0, 6.0], maxfev=20000,
                           bounds=([-np.inf, -np.inf, 0.3], [np.inf, np.inf, 200]))
        r = y - f(t, *p)
        res['exp'] = {'a': round(p[0], 4), 'b': round(p[1], 4), 'tau_min': round(p[2], 3),
                      'se': [round(float(v), 4) for v in np.sqrt(np.diag(cov))], 'rms_resid': round(float(np.std(r)), 4),
                      'form': name + ' = a + b exp(-t / tau), t in minutes since the camera plug went on'}
    except Exception as e:  # noqa: BLE001
        res['exp'] = {'error': repr(e)[:200]}
    p = np.polyfit(t, y, 1)
    res['line'] = {'per_min': round(float(p[0]), 5), 'at_0': round(float(p[1]), 4),
                   'rms_resid': round(float(np.std(y - np.polyval(p, t))), 4)}
    return res


t = [r['minutes_on'] for r in probe_rows]
laws = {q: law(t, [r[q] for r in probe_rows], q) for q in ('ty', 'tx', 'scale_ppm', 'hot_mean_dn') if np.all(np.isfinite([r[q] for r in probe_rows]))}
if f0 is not None:
    laws['focus_from_probe_units'] = law(t, [r['focus_from_probe_units'] for r in probe_rows], 'focus')
if len(sweeps) > 1:
    laws['focus_from_sweeps'] = {'points': [[0.0 if j == 0 else sweep_res[j]['best_focus_change_units'], sweep_res[j]['minutes_on']]
                                            for j in range(len(sweeps))]}
hot = np.array([r['hot_mean_dn'] for r in probe_rows])
res = {'label': label, 'mode': start['mode'], 't_on_unix': t_on, 'p0': P0, 'control_registration': ctl,
       'hot_sites': int(len(ys)), 'probes': probe_rows, 'sweeps': sweep_res, 'laws': laws,
       'camera_w_mean': round(float(w.mean()), 2) if len(w) else None,
       'camera_w_quartiles': [round(float(v), 2) for v in np.percentile(w, [25, 50, 75])] if len(w) else None,
       'live_view': gens,
       'correlation_hot_with_ty': round(float(np.corrcoef(hot, [r['ty'] for r in probe_rows])[0, 1]), 3) if np.all(np.isfinite(hot)) else None,
       'correlation_hot_with_scale': round(float(np.corrcoef(hot, [r['scale_ppm'] for r in probe_rows])[0, 1]), 3) if np.all(np.isfinite(hot)) else None,
       'conventions': {'ty_tx': 'px of the full frame; the content of probe k sits (ty, tx) from probe 0 (down, across)',
                       'scale_ppm': 'magnification of probe k against probe 0, about the frame centre',
                       'focus': 'units; best focus moved by this much (positive: to higher commanded positions)'}}
out.write_text(json.dumps(res, indent=1))
say('written', out)
print(json.dumps({k: v for k, v in res.items() if k not in ('probes',)}, indent=1))
