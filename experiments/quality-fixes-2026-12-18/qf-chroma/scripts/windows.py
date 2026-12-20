"""qf-chroma: the pass lines' window measures (record lines 1 to 4, 7 to 9).

    python windows.py --default <master> --raw <master> --log <render log> [--arm name=<master> ...]
                      [--mirror guided:<k> | guided-dark:<k> ...] [--gain g --floor f --dn d]
                      [--win x,y,s ...] [--hair x,y] [--inject]

Arms: the default arm, any product arm (`--arm`), and mirrors computed from the raw arm with this lane's
Python copy of the Rust filter (`--mirror`). Every arm is measured against the raw arm on the review's classes
(chromalib.classes). The default arm is also checked against the mirror of the product's smoothing on the raw
arm (control: the windows' numbers are the product's), and each product arm against its own mirror (line 7)
when `--arm guided-k<k>=...` or `guided-dark-k<k>=...` names it.

`--inject`: line 9's structure-free noise measure. Noise from the injected model (one frame's variance times
`--inject-scale`, default 0.25: the fold's band-0 ensemble reads about 0.29 of the model) is added to the raw
arm's camera RGB; each filter runs on the noisy and the clean copy; the rms of the OKLab a, b difference
between the two outputs (x100) is the noise the filter lets through, per class.
"""
import argparse

import numpy as np

import chromalib as L

ap = argparse.ArgumentParser()
ap.add_argument('--default', required=True)
ap.add_argument('--raw', required=True)
ap.add_argument('--log', required=True)
ap.add_argument('--arm', action='append', default=[])
ap.add_argument('--mirror', action='append', default=[])
ap.add_argument('--gain', type=float, default=0.404)
ap.add_argument('--floor', type=float, default=1.33)
ap.add_argument('--dn', type=float, default=14848.0)
ap.add_argument('--win', action='append', default=[])
ap.add_argument('--hair', default='4550,4550')
ap.add_argument('--inject', action='store_true')
ap.add_argument('--inject-scale', type=float, default=0.25)
a = ap.parse_args()
wins = [tuple(map(int, w.split(','))) for w in (a.win or ['2000,1700,400', '4950,2250,400', '4550,4550,400',
                                                           '6140,1856,400', '4800,5900,400'])]
hair = tuple(map(int, a.hair.split(',')))
white, black = L.baseline(a.raw)
c = L.cam_from_out(a.log)
ci = np.linalg.inv(c)
print('baseline white %.5f black %.6f; model gain %.4f DN/e floor %.3f DN, %.1f DN per unit' % (
    white, black, a.gain, a.floor, a.dn))


def mirror(spec, cam):
    kind, k = spec.split(':')
    if kind == 'smooth':
        return L.smooth_chroma(cam)
    return L.guided(cam, a.dn, a.gain, a.floor, float(k), dark_only=kind.startswith('guided-dark'), ratio=kind.endswith('ratio'))


summary = {}
for (x, y, s) in wins:
    pad = 8
    x0, y0 = max(x - pad, 0), max(y - pad, 0)
    r_full = L.read_crop(a.raw, x0, y0, s + 2 * pad).astype(np.float64)
    cam_full = (r_full @ c.T).astype(np.float32)
    sl = (slice(y - y0, y - y0 + s), slice(x - x0, x - x0 + s))
    r = r_full[sl]
    cam = cam_full[sl]
    arms = {'default': L.read_crop(a.default, x, y, s).astype(np.float64)}
    for spec in a.arm:
        name, path = spec.split('=', 1)
        arms[name] = L.read_crop(path, x, y, s).astype(np.float64)
    mirrors = {}
    for spec in ['smooth:0'] + a.mirror:
        mirrors[spec] = (mirror(spec, cam_full).astype(np.float64) @ ci.T)[sl]
    for spec in a.mirror:
        arms['mirror ' + spec] = mirrors[spec]
    print('\nwindow (%d, %d) %d px' % (x, y, s))
    # Control: the product's default arm against the mirror of its smoothing on the raw arm.
    lum = r @ L.LUMA
    off_core = lum < white
    for name, arr in [('default', arms['default'])] + [(n, arms[n]) for n in arms if n.startswith(('guided', 'dark'))]:
        spec = 'smooth:0' if name == 'default' else name.replace('guided-dark-k', 'guided-dark:').replace('guided-k', 'guided:')
        if spec not in mirrors:
            mirrors[spec] = (mirror(spec, cam_full).astype(np.float64) @ ci.T)[sl]
        m = mirrors[spec]
        err = np.abs(m - arr) / np.maximum(np.abs(arr), 1e-3)
        print('  mirror check %-18s against %-16s median relative difference %.2e, share under 1e-3 %.4f '
              '(off cores %.4f)' % (spec, name, np.median(err), np.mean(err < 1e-3),
                                    np.mean((err < 1e-3)[off_core])))
    cl = L.classes(r, cam, white, black)
    if (x, y) == hair:
        cl['hair'] = cl['lit']
    lab_r = L.oklab(r)
    labs = {k: L.oklab(v) for k, v in arms.items()}
    for name in ('bright', 'dark', 'flat', 'hair', 'core', 'ring'):
        if name not in cl:
            continue
        m = cl[name]
        n = int(m.sum())
        if n < 20:
            print('  %-6s %6d px, not judged' % (name, n))
            continue
        mr = L.measure(lab_r, lab_r, m)
        print('  %-6s %6d px | raw noise a/b %.2f/%.2f' % (name, n, mr['na'], mr['nb']))
        for arm, l in labs.items():
            q = L.measure(lab_r, l, m)
            neg = ((arms[arm][m] @ c.T) < -0.01).any(axis=1).mean()
            print('      %-22s dL %+.2f da %+.2f db %+.2f chroma x%.3f noise a/b %.2f/%.2f negR|B %.2f %%' % (
                arm, q['dL'], q['da'], q['db'], q['ratio'], q['na'], q['nb'], 100 * neg))
            summary.setdefault(arm, {})[(x, y, name)] = q
    # Line 4: cores against the default arm.
    m = cl['core']
    if m.sum() >= 20:
        for arm, l in labs.items():
            if arm == 'default':
                continue
            de = 100 * np.linalg.norm(l[m] - labs['default'][m], axis=1)
            print('  cores: %-22s OKLab difference against the default x100: median %.2f p99 %.2f max %.2f' % (
                arm, np.median(de), np.percentile(de, 99), de.max()))
    if a.inject:
        rng = np.random.default_rng(x * 7 + y)
        g = cam_full.astype(np.float64)
        s_dn = np.maximum(g * a.dn, 0)
        sd = np.sqrt(a.inject_scale * (a.gain * s_dn + a.floor ** 2)) / a.dn
        noisy = (g + rng.normal(0, 1, g.shape) * sd).astype(np.float32)
        specs = ['smooth:0'] + a.mirror + ['raw:0']
        for name in ('bright', 'flat', 'hair', 'dark'):
            if name not in cl or cl[name].sum() < 20:
                continue
            m = cl[name]
            row = []
            for spec in specs:
                f = (lambda v: v) if spec == 'raw:0' else (lambda v, sp=spec: mirror(sp, v))
                o1 = L.oklab((f(noisy).astype(np.float64) @ ci.T)[sl])
                o0 = L.oklab((f(cam_full).astype(np.float64) @ ci.T)[sl])
                d = 100 * (o1 - o0)
                row.append('%s %.2f/%.2f' % (spec, d[..., 1][m].std(), d[..., 2][m].std()))
            print('  injected noise let through, %-6s: %s' % (name, '; '.join(row)))

print('\nLINES (each arm against the default arm where a ratio of noise is asked)')
for arm in summary:
    if arm == 'default':
        continue
    worst = {'dark': 0, 'bright': 9, 'noise': 0}
    for (x, y, name), q in summary[arm].items():
        d = summary['default'][(x, y, name)]
        if name == 'dark':
            worst['dark'] = max(worst['dark'], q['ratio'])
        if name == 'bright':
            worst['bright'] = min(worst['bright'], q['ratio'])
        if name in ('bright', 'flat', 'hair'):
            worst['noise'] = max(worst['noise'], q['na'] / d['na'], q['nb'] / d['nb'])
    print('  %-22s dark side max x%.3f (line <= 1.10 %s); bright side min x%.3f (line >= 0.95 %s); '
          'noise worst ratio %.3f (line <= 1.15 %s)' % (
              arm, worst['dark'], 'PASS' if worst['dark'] <= 1.10 else 'FAIL', worst['bright'],
              'PASS' if worst['bright'] >= 0.95 else 'FAIL', worst['noise'],
              'PASS' if worst['noise'] <= 1.15 else 'FAIL'))
d = summary['default']
print('  default: dark x%.3f..%.3f, bright x%.3f..%.3f' % (
    min(q['ratio'] for k, q in d.items() if k[2] == 'dark'), max(q['ratio'] for k, q in d.items() if k[2] == 'dark'),
    min(q['ratio'] for k, q in d.items() if k[2] == 'bright'), max(q['ratio'] for k, q in d.items() if k[2] == 'bright')))
