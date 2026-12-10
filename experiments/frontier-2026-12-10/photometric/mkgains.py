"""Factor files for the diagnostic engine's STREHL_AUDIT_GROUP_GAIN (each group's samples are DIVIDED by its factor).

  python mkgains.py equalise <series json> <out.txt>            factor = 1 + wander_k (E_med): removes the measured wander
  python mkgains.py flat <series json> <out.txt>                factor = level / stack median: everything removed
  python mkgains.py smooth <series json> <out.txt>              factor = level / robust smooth trend (sigma 8 planes)
  python mkgains.py lamp <series json> <out.txt> [rms] [lag1] [seed]
                                                               plants an AR(1) series p_k (default rms 0.02, lag-1 0.34:
                                                               tonight's lamp at an 11.5 s plane cadence); factor = 1 / p_k
  python mkgains.py delta <series json> <out.txt> <amount> <plane> [<plane> ...]
                                                               plants (1 + amount) on the named planes (1-based); factor = 1 / p_k
  python mkgains.py both <series json> <out.txt> [rms] [lag1] [seed]
                                                               the lamp plant on top of the equalised stack: factor = (1 + wander_k) / p_k
A second file <out>.json keeps the planted series by plane for the analysis.
"""
import json
import sys

import numpy as np


def ar1(n, rms, lag1, seed):
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    x[0] = rng.normal()
    for i in range(1, n):
        x[i] = lag1 * x[i - 1] + np.sqrt(1 - lag1 ** 2) * rng.normal()
    x -= x.mean()
    return 1.0 + rms * x / x.std()


def smooth_trend(y, sigma=8.0, iters=3):
    n = len(y)
    x = np.arange(n, dtype=float)
    rw = np.ones(n)
    t = np.zeros(n)
    for _ in range(iters + 1):
        for i in range(n):
            w = np.exp(-0.5 * ((x - i) / sigma) ** 2) * rw
            t[i] = np.polyval(np.polyfit(x - i, y, 1, w=np.sqrt(w)), 0.0)
        res = y - t
        s = 1.4826 * np.median(np.abs(res - np.median(res))) + 1e-12
        rw = 1.0 / np.maximum(1.0, np.abs(res) / (2.5 * s)) ** 2
    return t


def main():
    mode, src, out = sys.argv[1:4]
    r = json.load(open(src))
    files, planes = r['files'], r['planes']
    w = np.array(r['estimators']['med']['wander'])
    n = len(files)
    if mode == 'equalise':
        planted = np.ones(n)
        factor = 1.0 + w
    elif mode == 'flat':
        # every plane brought to the stack's median level: wander, steps and the slow trend all removed
        g = np.array(r['estimators']['med']['g'])
        planted = np.ones(n)
        factor = g / np.median(g)
    elif mode == 'smooth':
        # the level over a robust smooth trend (Gaussian-weighted local line, sigma 8 planes, 3 reweightings):
        # wander and steps removed, a step left as a ramp about 20 planes long
        g = np.log(np.array(r['estimators']['med']['g']))
        factor = np.exp(g - smooth_trend(g))
        planted = np.ones(n)
    elif mode in ('lamp', 'both'):
        rms = float(sys.argv[4]) if len(sys.argv) > 4 else 0.02
        lag = float(sys.argv[5]) if len(sys.argv) > 5 else 0.34
        seed = int(sys.argv[6]) if len(sys.argv) > 6 else 11
        planted = ar1(n, rms, lag, seed)
        factor = (1.0 + w if mode == 'both' else 1.0) / planted
    elif mode == 'delta':
        amount = float(sys.argv[4])
        hit = set(int(v) for v in sys.argv[5:])
        planted = np.array([1.0 + amount if p in hit else 1.0 for p in planes])
        factor = 1.0 / planted
    else:
        raise SystemExit(__doc__)
    with open(out, 'w') as f:
        for name, c in zip(files, factor):
            f.write('%s %.8f\n' % (name.split('.')[0], c))
    json.dump({'mode': mode, 'planes': planes, 'files': files, 'planted': planted.tolist(), 'factor': factor.tolist(),
               'measured_wander': w.tolist()}, open(out + '.json', 'w'))
    print(mode, n, 'groups; planted rms %.4f p2p %.4f; factor range %.4f..%.4f' % (planted.std(), planted.max() - planted.min(),
                                                                                factor.min(), factor.max()))


if __name__ == '__main__':
    main()
