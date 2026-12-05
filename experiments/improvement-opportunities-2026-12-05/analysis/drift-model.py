"""Fit a warm-up law to the twin-plane drift series.

  python drift-model.py <twins.json> <series.jsonl> <out.json>

Per pass the medians over the ten positions of the fitted shift, scale and roll (twin-register.py)
against the first pass. Two things are reported.

1. Plain differences across each ten-minute interval (lamp off, camera off), with the change over the
   ten minutes before it for comparison: the perturbation test itself, no model.
2. One exponential approach, value(t) = v_inf + (v_on - v_inf) exp(-(t - t_on) / tau), fitted to the
   vertical walk on the four passes after the camera came back (the switch-on time is known), and
   then, with that tau held, to the first warm-up (passes up to 21 min) with the switch-on time free:
   if one law describes both, the fitted switch-on time must fall a few minutes before the first
   pass (the camera was switched on for focusing before the series began) and the residuals must be
   small against the walk. Four points and three parameters: the fit says what tau is compatible
   with, not how well an exponential describes the camera.
"""
import json
import sys

import numpy as np
from scipy.optimize import least_squares

t = json.load(open(sys.argv[1]))
t0 = t['reference_began_unix']
marks = {}
for line in open(sys.argv[2]):
    r = json.loads(line)
    if r.get('label') in ('light', 'camera'):
        marks.setdefault((r['label'], r['on']), []).append((r['unix'] - t0) / 60)
rows = []
for p in sorted(t['passes'], key=lambda p: p['began_unix']):
    f = [x for x in p['fits'] if x]
    m = lambda k: float(np.median([x[k] for x in f]))
    mid = [x['scale_ppm'] for x in f][4:6]
    rows.append({'label': p['label'], 'minutes': (p['began_unix'] - t0) / 60, 'ty': m('ty'), 'tx': m('tx'),
                 'scale_ppm': m('scale_ppm'), 'scale_mid_ppm': float(np.mean(mid)), 'rot_urad': m('rot_urad'), 'resid': m('resid_rms')})
R = {r['label']: r for r in rows}
out = {'marks_minutes': {'%s %s' % k: [round(v, 1) for v in vs] for k, vs in marks.items()}}


def diff(a, b):
    return {k: round(R[b][k] - R[a][k], 2) for k in ('ty', 'tx', 'scale_ppm', 'scale_mid_ppm', 'rot_urad', 'resid')} | {
        'minutes': round(R[b]['minutes'] - R[a]['minutes'], 1)}


out['before_lamp_off (p8 to p10)'] = diff('twin-p8', 'twin-p10-prelamp')
out['lamp_off (p10 to lamp0)'] = diff('twin-p10-prelamp', 'twin-p11-lamp0')
out['lamp_back_on (lamp0 to lamp7)'] = diff('twin-p11-lamp0', 'twin-p14-lamp7')
out['camera_off (precam to cam0)'] = diff('twin-p15-precam', 'twin-p16-cam0')
out['camera_back_on (cam0 to cam7)'] = diff('twin-p16-cam0', 'twin-p19-cam7')
t_on = marks[('camera', True)][-1]
after = [r for r in rows if r['label'].startswith('twin-p1') and 'cam' in r['label'] and 'pre' not in r['label']]
x = np.array([r['minutes'] for r in after])
for key in ('ty', 'scale_mid_ppm'):
    y = np.array([r[key] for r in after])

    def res(p):
        return p[0] + (p[1] - p[0]) * np.exp(-(x - t_on) / p[2]) - y
    best = None
    for tau0 in (3, 6, 12, 25):
        s = least_squares(res, [y[-1] - (y[0] - y[-1]), y[0], tau0], bounds=([-np.inf, -np.inf, 0.5], [np.inf, np.inf, 200]))
        if best is None or s.cost < best.cost:
            best = s
    out['after_camera_on ' + key] = {'v_inf': round(float(best.x[0]), 2), 'v_on': round(float(best.x[1]), 2), 'tau_min': round(float(best.x[2]), 1),
                                     'rms_residual': round(float(np.sqrt((best.fun ** 2).mean())), 3),
                                     'rate_first_2_min_per_min': round(float((y[1] - y[0]) / (x[1] - x[0])), 2),
                                     'tau_scan_rms': {str(tau): round(float(np.sqrt((np.linalg.lstsq(
                                         np.stack([np.ones_like(x), np.exp(-(x - t_on) / tau)], 1), y, rcond=None)[1] / len(x))[0])), 3)
                                         if len(x) > 2 else None for tau in (2, 4, 6, 8, 12, 20, 40)}}
first = [r for r in rows if r['minutes'] < 21]
x1 = np.array([0.0] + [r['minutes'] for r in first])
for key in ('ty',):
    y1 = np.array([0.0] + [r[key] for r in first])
    scan = {}
    for tau in (4, 6, 8, 12, 20):
        def res1(p):
            return p[0] + (p[1] - p[0]) * np.exp(-(x1 - p[2]) / tau) - y1
        s = least_squares(res1, [-5.0, 1.0, -5.0], bounds=([-50, -50, -60], [50, 50, 0]))
        scan[str(tau)] = {'t_on_min': round(float(s.x[2]), 1), 'v_inf': round(float(s.x[0]), 2), 'rms': round(float(np.sqrt((s.fun ** 2).mean())), 3)}
    out['first_warm_up ' + key] = scan
out['rows'] = [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()} for r in rows]
json.dump(out, open(sys.argv[3], 'w'), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))
